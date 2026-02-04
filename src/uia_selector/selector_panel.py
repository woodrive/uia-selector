"""Selector panel widgets for displaying and copying selector paths."""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
                                QTextEdit, QPushButton, QListWidgetItem, QCheckBox,
                                QLabel, QGroupBox, QApplication)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor
import uiautomation as auto
from . import uia_helper
from typing import List, Dict, Tuple


class SelectorPanel(QWidget):
    """Combined widget for selector list and text display."""

    selector_item_selected = Signal(object)  # Emits the control at selected index

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._selector_path = []
        self._controls = []  # Store controls for each level

    def _setup_ui(self):
        """Setup the UI layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Selector list widget
        list_label = QLabel("选择器路径:")
        layout.addWidget(list_label)

        self.selector_list = QListWidget()
        self.selector_list.setAlternatingRowColors(True)
        self.selector_list.itemClicked.connect(self._on_list_item_clicked)
        layout.addWidget(self.selector_list)

        # Selector text edit
        text_label = QLabel("选择器代码:")
        layout.addWidget(text_label)

        self.selector_text = QTextEdit()
        self.selector_text.setReadOnly(True)
        self.selector_text.setMaximumHeight(150)

        # Use monospace font for code
        code_font = QFont("Consolas", 9)
        if not code_font.exactMatch():
            code_font = QFont("Courier New", 9)
        self.selector_text.setFont(code_font)

        layout.addWidget(self.selector_text)

        # Button layout
        button_layout = QHBoxLayout()
        button_layout.setSpacing(5)

        self.prev_button = QPushButton("前级")
        self.next_button = QPushButton("后级")
        self.copy_button = QPushButton("复制")
        self.copy_single_button = QPushButton("复制为单行")

        button_layout.addWidget(self.prev_button)
        button_layout.addWidget(self.next_button)
        button_layout.addStretch()
        button_layout.addWidget(self.copy_button)
        button_layout.addWidget(self.copy_single_button)

        layout.addLayout(button_layout)

        # Connect buttons
        self.copy_button.clicked.connect(self._copy_multiline)
        self.copy_single_button.clicked.connect(self._copy_singleline)

    def _on_list_item_clicked(self, item: QListWidgetItem):
        """Handle list item click - emit control at that level."""
        index = self.selector_list.row(item)
        if 0 <= index < len(self._controls):
            control = self._controls[index]
            self.selector_item_selected.emit(control)

    def display_selector(self, control: auto.Control):
        """
        Display the selector path for the given control.

        Args:
            control: The UI Automation control
        """
        if not control:
            self.clear_selector()
            return

        try:
            # Build selector path
            self._selector_path = uia_helper.build_selector_path(control)

            # Build controls list (path from root to target)
            self._controls = self._build_controls_list(control)

            # Update list widget
            self.selector_list.clear()
            for i, selector_dict in enumerate(self._selector_path):
                # Get the key (wnd or ctrl) and items
                key = list(selector_dict.keys())[0]
                items = selector_dict[key]

                # Format display text - simple and compact
                item_strs = []
                for prop_name, prop_value in items:
                    # Truncate long values
                    display_value = prop_value if len(prop_value) <= 40 else prop_value[:37] + "..."
                    item_strs.append(f"{prop_name}='{display_value}'")

                display_text = f"[{i+1}] {key}: {', '.join(item_strs)}"

                list_item = QListWidgetItem(display_text)
                self.selector_list.addItem(list_item)

            # Update text edit
            self._update_selector_text()

        except Exception as e:
            print(f"Error displaying selector: {e}")

    def _build_controls_list(self, control: auto.Control) -> List[auto.Control]:
        """Build list of controls from root to target."""
        controls = []
        current = control

        # Build path from control to root
        while current:
            controls.append(current)
            try:
                parent = current.GetParentControl()
                if not parent or parent == current:
                    break
                current = parent
            except:
                break

        # Reverse to get root to control
        controls.reverse()
        return controls

    def _update_selector_text(self):
        """Update the selector text display."""
        if not self._selector_path:
            self.selector_text.clear()
            return

        # Format as Python list of dicts
        text = "[\n"
        for i, selector_dict in enumerate(self._selector_path):
            key = list(selector_dict.keys())[0]
            items = selector_dict[key]

            text += f"    {{'{key}': ["

            item_strs = []
            for prop_name, prop_value in items:
                # Escape single quotes in values
                escaped_value = prop_value.replace("'", "\\'")
                item_strs.append(f"('{prop_name}', '{escaped_value}')")

            text += ", ".join(item_strs)
            text += "]}"

            if i < len(self._selector_path) - 1:
                text += ","
            text += "\n"

        text += "]"

        self.selector_text.setPlainText(text)

    def _copy_multiline(self):
        """Copy selector as multi-line formatted text."""
        text = self.selector_text.toPlainText()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)

    def _copy_singleline(self):
        """Copy selector as single-line (minified) text."""
        if not self._selector_path:
            return

        # Format as single line
        text = "["
        parts = []
        for selector_dict in self._selector_path:
            key = list(selector_dict.keys())[0]
            items = selector_dict[key]

            item_strs = []
            for prop_name, prop_value in items:
                escaped_value = prop_value.replace("'", "\\'")
                item_strs.append(f"('{prop_name}', '{escaped_value}')")

            parts.append(f"{{'{key}': [{', '.join(item_strs)}]}}")

        text += ", ".join(parts)
        text += "]"

        clipboard = QApplication.clipboard()
        clipboard.setText(text)

    def clear_selector(self):
        """Clear the selector display."""
        self.selector_list.clear()
        self.selector_text.clear()
        self._selector_path = []

    def select_last_item(self):
        """Select the last item in the selector list (the target element)."""
        if self.selector_list.count() > 0:
            last_index = self.selector_list.count() - 1
            last_item = self.selector_list.item(last_index)
            self.selector_list.setCurrentItem(last_item)
            # Trigger the selection signal
            if 0 <= last_index < len(self._controls):
                control = self._controls[last_index]
                self.selector_item_selected.emit(control)
