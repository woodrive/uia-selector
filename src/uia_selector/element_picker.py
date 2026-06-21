"""Element picker tool for selecting UI elements with crosshair cursor."""

from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, Signal, QTimer, QRect, QPoint, QEvent
from PySide6.QtGui import QPainter, QPen, QColor, QCursor, QFont
import uiautomation as auto
from . import uia_helper
from .coordinate_helper import get_coordinate_helper
import ctypes
from ctypes import wintypes


class ElementPicker(QWidget):
    """Overlay widget for picking UI elements with crosshair cursor."""

    element_picked = Signal(object)  # Emits the picked Control object
    cancelled = Signal()  # Emits when picking is cancelled

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_active = False
        self._current_control = None
        self._highlight_rect = None
        self._element_info = ""
        self._was_cancelled = False

        # Setup overlay window - click-through
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool |
            Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

        # Timer for tracking mouse position
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_highlight)
        self._timer.setInterval(50)  # Update every 50ms

        # Timer for checking Ctrl+Click
        self._click_timer = QTimer(self)
        self._click_timer.timeout.connect(self._check_ctrl_click)
        self._click_timer.setInterval(10)  # Check every 10ms

        # Windows API for keyboard state
        self._user32 = ctypes.windll.user32
        self.VK_CONTROL = 0x11
        self.VK_LBUTTON = 0x01
        
        # Coordinate helper for DPI scaling
        self._coord_helper = get_coordinate_helper()

    def start_picking(self):
        """Start the element picking mode."""
        if self._is_active:
            return

        self._is_active = True

        # Make window fullscreen
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)

        # Change cursor to crosshair
        QApplication.setOverrideCursor(QCursor(Qt.CrossCursor))

        # Show overlay and start tracking
        self.show()
        self._timer.start()
        self._click_timer.start()

    def stop_picking(self):
        """Stop the element picking mode."""
        if not self._is_active:
            return

        self._is_active = False
        self._timer.stop()
        self._click_timer.stop()
        self.hide()

        # Restore cursor
        QApplication.restoreOverrideCursor()

        self._current_control = None
        self._highlight_rect = None
        self._element_info = ""
        
        # Notify if cancelled
        if self._was_cancelled:
            self.cancelled.emit()
            self._was_cancelled = False

    def _check_ctrl_click(self):
        """Check if Ctrl is pressed to select element or ESC to cancel."""
        if not self._is_active:
            return

        try:
            # Check for ESC key to cancel
            VK_ESCAPE = 0x1B
            esc_state = self._user32.GetAsyncKeyState(VK_ESCAPE)
            if (esc_state & 0x8000) != 0:
                self._was_cancelled = True
                self.stop_picking()
                return

            # Check if Ctrl is pressed
            ctrl_state = self._user32.GetAsyncKeyState(self.VK_CONTROL)
            ctrl_pressed = (ctrl_state & 0x8000) != 0

            # If Ctrl is pressed and we have a current control, pick it
            if ctrl_pressed and self._current_control:
                # Emit the picked control
                self.element_picked.emit(self._current_control)
                self.stop_picking()

        except Exception as e:
            print(f"Error checking Ctrl key: {e}")

    def _update_highlight(self):
        """Update the highlighted element based on cursor position."""
        if not self._is_active:
            return

        try:
            # Use GetCursorPos directly for physical screen coordinates that match UIA
            pt = ctypes.wintypes.POINT()
            self._user32.GetCursorPos(ctypes.byref(pt))
            screen_x, screen_y = pt.x, pt.y

            # Get control at cursor position
            control = uia_helper.get_control_at_point(screen_x, screen_y)

            # ElementFromPoint often returns a container (e.g. TreeControl) instead of
            # the actual child item (TreeItemControl). Drill down via bounding rects.
            if control:
                deeper = self._find_deepest_child_at_point(control, screen_x, screen_y)
                if deeper:
                    control = deeper

            if control:
                self._current_control = control

                # Get bounding rectangle and adjust for DPI
                try:
                    rect = control.BoundingRectangle
                    left, top, width, height = self._coord_helper.adjust_bounding_rectangle(rect)
                    self._highlight_rect = QRect(left, top, width, height)
                except:
                    self._highlight_rect = None

                # Get element info for display
                try:
                    control_type = control.ControlTypeName
                    name = control.Name
                    if name:
                        self._element_info = f"{control_type}: {name}"
                    else:
                        self._element_info = control_type
                except:
                    self._element_info = "Unknown"
            else:
                self._current_control = None
                self._highlight_rect = None
                self._element_info = ""

            # Trigger repaint
            self.update()

        except Exception as e:
            print(f"Error updating highlight: {e}")

    def paintEvent(self, event):
        """Paint the highlight rectangle and element info."""
        if not self._highlight_rect:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw highlight rectangle
        pen = QPen(QColor(255, 0, 0), 3)  # Red border, 3px width
        painter.setPen(pen)
        painter.drawRect(self._highlight_rect)

        # Draw semi-transparent fill
        fill_color = QColor(255, 0, 0, 30)  # Red with alpha
        painter.fillRect(self._highlight_rect, fill_color)

        # Draw element info text
        if self._element_info:
            # Position text at top-left of highlight rect
            text_x = self._highlight_rect.left() + 5
            text_y = self._highlight_rect.top() - 5

            # Ensure text is visible on screen
            if text_y < 20:
                text_y = self._highlight_rect.top() + 20

            # Draw text background
            font = QFont("Arial", 10, QFont.Bold)
            painter.setFont(font)

            # Calculate text size
            metrics = painter.fontMetrics()
            text_width = metrics.horizontalAdvance(self._element_info)
            text_height = metrics.height()

            # Draw background rectangle
            bg_rect = QRect(text_x - 3, text_y - text_height, text_width + 6, text_height + 4)
            painter.fillRect(bg_rect, QColor(255, 255, 0, 200))  # Yellow background

            # Draw text
            painter.setPen(QColor(0, 0, 0))  # Black text
            painter.drawText(text_x, text_y, self._element_info)

    def _find_deepest_child_at_point(self, control, x, y, depth=0):
        """Recursively find the deepest child whose bounding rect contains (x, y).

        ElementFromPoint skips 'virtual' children like TreeItemControl; this
        compensates by walking children and comparing bounding rectangles.
        """
        if depth > 10:
            return None
        try:
            child = control.GetFirstChildControl()
            while child:
                try:
                    rect = child.BoundingRectangle
                    if (rect.left <= x <= rect.right
                            and rect.top <= y <= rect.bottom
                            and rect.right > rect.left
                            and rect.bottom > rect.top):
                        deeper = self._find_deepest_child_at_point(child, x, y, depth + 1)
                        return deeper if deeper else child
                except Exception:
                    pass
                try:
                    child = child.GetNextSiblingControl()
                except Exception:
                    break
        except Exception:
            pass
        return None

    def _check_escape_key(self):
        """Check if ESC key is pressed to cancel picking."""
        try:
            VK_ESCAPE = 0x1B
            esc_state = self._user32.GetAsyncKeyState(VK_ESCAPE)
            if (esc_state & 0x8000) != 0:
                self.stop_picking()
        except Exception as e:
            print(f"Error checking ESC key: {e}")


class ElementPickerButton(QWidget):
    """Button widget that activates element picker when clicked."""

    element_picked = Signal(object)  # Emits the picked Control object
    cancelled = Signal()  # Emits when picking is cancelled

    def __init__(self, parent=None):
        super().__init__(parent)
        self._picker = ElementPicker()
        self._picker.element_picked.connect(self._on_element_picked)
        self._picker.cancelled.connect(self._on_cancelled)

    def start_picking(self):
        """Start the element picking mode."""
        self._picker.start_picking()

    def _on_element_picked(self, control):
        """Handle element picked from picker."""
        self.element_picked.emit(control)
        
    def _on_cancelled(self):
        """Handle picking cancelled."""
        self.cancelled.emit()
