"""Main UI Inspector application window."""

from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                                QSplitter, QTabWidget, QToolBar, QPushButton,
                                QStatusBar, QMessageBox)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
import uiautomation as auto

from .tree_panel import TreePanel
from .property_panel import PropertyPanel
from .selector_panel import SelectorPanel
from .element_picker import ElementPickerButton
from .coordinate_helper import get_coordinate_helper


class UIInspector(QMainWindow):
    """Main window for UI Automation Inspector."""

    def __init__(self):
        super().__init__()
        self._current_control = None
        self._setup_ui()
        self._connect_signals()
        self._load_initial_tree()

    def _setup_ui(self):
        """Setup the main UI layout."""
        self.setWindowTitle("UI Automation Inspector")
        self.setGeometry(100, 100, 1400, 800)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # Create toolbar
        self._create_toolbar()

        # Create tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        # Create main tab (查找目标)
        main_tab = self._create_main_tab()
        self.tab_widget.addTab(main_tab, "查找目标")

        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Add author and version info to the right side of status bar
        from PySide6.QtWidgets import QLabel
        version_label = QLabel("Powered by Bosu v1.0.0")
        version_label.setStyleSheet("color: gray; font-size: 10px;")
        self.status_bar.addPermanentWidget(version_label)

    def _create_toolbar(self):
        """Create the toolbar with action buttons."""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Refresh button
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self._refresh_tree)
        toolbar.addAction(refresh_action)

        toolbar.addSeparator()

        # Desktop root button
        desktop_action = QAction("桌面根节点", self)
        desktop_action.triggered.connect(self._load_desktop_root)
        toolbar.addAction(desktop_action)

        # Foreground window button
        foreground_action = QAction("前台窗口", self)
        foreground_action.triggered.connect(self._load_foreground_window)
        toolbar.addAction(foreground_action)

        toolbar.addSeparator()

        # Element picker button
        picker_action = QAction("选择元素 (Ctrl+Shift+F)", self)
        picker_action.triggered.connect(self._start_element_picker)
        toolbar.addAction(picker_action)

        # Highlight toggle button
        self.highlight_action = QAction("高亮显示", self)
        self.highlight_action.setCheckable(True)
        self.highlight_action.toggled.connect(self._toggle_highlight)
        toolbar.addAction(self.highlight_action)

    def _create_main_tab(self) -> QWidget:
        """Create the main tab with all panels."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create main splitter (horizontal)
        main_splitter = QSplitter(Qt.Horizontal)

        # Left panel: Tree + Property (vertical split)
        left_splitter = QSplitter(Qt.Vertical)
        self.tree_panel = TreePanel()
        self.tree_property_panel = PropertyPanel()
        left_splitter.addWidget(self.tree_panel)
        left_splitter.addWidget(self.tree_property_panel)
        left_splitter.setSizes([400, 200])  # Tree larger than properties
        main_splitter.addWidget(left_splitter)

        # Middle panel: Selector
        self.selector_panel = SelectorPanel()
        main_splitter.addWidget(self.selector_panel)

        # Right panel: Properties (for selector path selection)
        self.selector_property_panel = PropertyPanel()
        main_splitter.addWidget(self.selector_property_panel)

        # Set initial sizes (30%, 35%, 35%)
        main_splitter.setSizes([400, 500, 500])

        layout.addWidget(main_splitter)

        return tab

    def _connect_signals(self):
        """Connect signals between components."""
        # Tree selection -> update left property panel
        self.tree_panel.element_selected.connect(self._on_tree_element_selected)

        # Selector list selection -> update right property panel
        self.selector_panel.selector_item_selected.connect(self._on_selector_item_selected)

        # Element picker
        self.picker_button = ElementPickerButton(self)
        self.picker_button.element_picked.connect(self._on_element_picked)
        self.picker_button.cancelled.connect(self._on_picker_cancelled)

        # Highlight overlay
        self._highlight_overlay = None
        self._highlight_control = None
        
        # Coordinate helper
        self._coord_helper = get_coordinate_helper()

    def _on_tree_element_selected(self, control: auto.Control):
        """Handle element selection from tree."""
        if not control:
            return

        self._current_control = control

        # Update left property panel (tree selection)
        self.tree_property_panel.display_properties(control)

        # Update selector panel
        self.selector_panel.display_selector(control)

        # Select the last item in selector panel to keep it synchronized
        self.selector_panel.select_last_item()

        # Update highlight if enabled
        if self.highlight_action.isChecked():
            self._update_highlight(control)

        # Update status bar
        try:
            control_type = control.ControlTypeName
            name = control.Name
            if name:
                status_text = f"Selected: {control_type} - {name}"
            else:
                status_text = f"Selected: {control_type}"
            self.status_bar.showMessage(status_text)
        except:
            self.status_bar.showMessage("Element selected")

    def _on_selector_item_selected(self, control: auto.Control):
        """Handle element selection from selector list."""
        if not control:
            return

        # Update right property panel (selector selection)
        self.selector_property_panel.display_properties(control)

        # Update highlight if enabled
        if self.highlight_action.isChecked():
            self._update_highlight(control)

    def _toggle_highlight(self, checked: bool):
        """Toggle highlight display on/off."""
        if checked:
            # Enable highlight for current control
            if self._current_control:
                self._update_highlight(self._current_control)
        else:
            # Disable highlight
            self._clear_highlight()

    def _update_highlight(self, control: auto.Control):
        """Update the highlight overlay for the given control."""
        try:
            # Clear existing highlight
            self._clear_highlight()

            # Get bounding rectangle and adjust for DPI
            rect = control.BoundingRectangle
            left, top, width, height = self._coord_helper.adjust_bounding_rectangle(rect)

            # Create highlight overlay
            from PySide6.QtWidgets import QWidget
            from PySide6.QtCore import QRect
            from PySide6.QtGui import QPainter, QPen, QColor

            class HighlightOverlay(QWidget):
                def __init__(self, left, top, width, height):
                    super().__init__()
                    self.highlight_rect = QRect(left, top, width, height)
                    self.setWindowFlags(Qt.WindowStaysOnTopHint |
                                      Qt.FramelessWindowHint |
                                      Qt.Tool |
                                      Qt.WindowTransparentForInput)
                    self.setAttribute(Qt.WA_TranslucentBackground)
                    self.setAttribute(Qt.WA_TransparentForMouseEvents)
                    self.setGeometry(self.highlight_rect)

                def paintEvent(self, event):
                    painter = QPainter(self)
                    painter.setRenderHint(QPainter.Antialiasing)
                    pen = QPen(QColor(255, 0, 0), 3)
                    painter.setPen(pen)
                    painter.drawRect(0, 0, self.width() - 1, self.height() - 1)

            self._highlight_overlay = HighlightOverlay(left, top, width, height)
            self._highlight_overlay.show()
            self._highlight_control = control

        except Exception as e:
            print(f"Error updating highlight: {e}")

    def _clear_highlight(self):
        """Clear the highlight overlay."""
        if self._highlight_overlay:
            self._highlight_overlay.close()
            self._highlight_overlay = None
        self._highlight_control = None

    def _on_element_picked(self, control: auto.Control):
        """Handle element picked from picker tool."""
        # Show main window again
        self.show()
        
        if not control:
            return

        self._current_control = control

        # Update both property panels with the picked element
        self.tree_property_panel.display_properties(control)
        self.selector_property_panel.display_properties(control)

        # Update selector panel
        self.selector_panel.display_selector(control)

        # Load tree with the top-level window as root
        self._load_tree_from_element(control)

        # Select the last item in selector list (the target element)
        self.selector_panel.select_last_item()

        # Update highlight if enabled
        if self.highlight_action.isChecked():
            self._update_highlight(control)

        # Update status bar
        try:
            control_type = control.ControlTypeName
            name = control.Name
            if name:
                status_text = f"Picked: {control_type} - {name}"
            else:
                status_text = f"Picked: {control_type}"
            self.status_bar.showMessage(status_text)
        except:
            self.status_bar.showMessage("Element picked")
        
    def _on_picker_cancelled(self):
        """Handle element picker cancelled."""
        # Show main window again when cancelled
        self.show()
        self.status_bar.showMessage("Element selection cancelled")

    def _load_initial_tree(self):
        """Load the initial tree (desktop root)."""
        try:
            self.tree_panel.load_root(use_foreground=False)
            self.status_bar.showMessage("Loaded desktop root")
        except Exception as e:
            self.status_bar.showMessage(f"Error loading tree: {e}")
            QMessageBox.warning(self, "Error", f"Failed to load UI tree: {e}")

    def _refresh_tree(self):
        """Refresh the current tree."""
        try:
            self.tree_panel.refresh()
            self.status_bar.showMessage("Tree refreshed")
        except Exception as e:
            self.status_bar.showMessage(f"Error refreshing tree: {e}")

    def _load_desktop_root(self):
        """Load desktop root in tree."""
        try:
            self.tree_panel.load_root(use_foreground=False)
            self.status_bar.showMessage("Loaded desktop root")
        except Exception as e:
            self.status_bar.showMessage(f"Error loading desktop root: {e}")

    def _load_foreground_window(self):
        """Load foreground window in tree."""
        try:
            self.tree_panel.load_root(use_foreground=True)
            self.status_bar.showMessage("Loaded foreground window")
        except Exception as e:
            self.status_bar.showMessage(f"Error loading foreground window: {e}")

    def _load_tree_from_element(self, control: auto.Control):
        """Load tree with the top-level window of the element as root."""
        try:
            # Find the top-level window (process node)
            current = control
            top_window = None

            # Walk up to find the top-level window
            while current:
                try:
                    # Check if this is a window
                    if current.NativeWindowHandle:
                        top_window = current
                    parent = current.GetParentControl()
                    if not parent or parent == current:
                        break
                    # Stop at desktop level
                    if parent.ControlTypeName == "PaneControl" and parent.ClassName == "#32769":
                        break
                    current = parent
                except:
                    break

            # Load tree with the top window as root
            if top_window:
                self.tree_panel.load_from_control(top_window)
                # Use QTimer to delay selection slightly to ensure tree is ready
                from PySide6.QtCore import QTimer
                QTimer.singleShot(100, lambda: self.tree_panel.select_control(control))
            else:
                # Fallback to selecting in current tree
                self.tree_panel.select_control(control)

        except Exception as e:
            print(f"Error loading tree from element: {e}")
            import traceback
            traceback.print_exc()


    def _start_element_picker(self):
        """Start the element picker tool."""
        try:
            # Hide main window temporarily
            self.hide()

            # Small delay to ensure window is hidden
            from PySide6.QtCore import QTimer
            QTimer.singleShot(100, self._activate_picker)

        except Exception as e:
            self.show()
            self.status_bar.showMessage(f"Error starting picker: {e}")

    def _activate_picker(self):
        """Activate the picker after window is hidden."""
        self.picker_button.start_picking()

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        # Ctrl+Shift+F to start element picker
        if (event.key() == Qt.Key_F and
            event.modifiers() == (Qt.ControlModifier | Qt.ShiftModifier)):
            self._start_element_picker()
        else:
            super().keyPressEvent(event)


def main():
    """Main entry point for the application."""
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("UI Automation Inspector")

    window = UIInspector()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
