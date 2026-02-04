"""Tree panel widget for displaying UI element hierarchy."""

from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QHeaderView
from PySide6.QtCore import Signal, Qt
import uiautomation as auto
from typing import Optional
from . import uia_helper


class TreePanel(QTreeWidget):
    """Tree widget for displaying UI element hierarchy with lazy loading."""

    element_selected = Signal(object)  # Emits the selected Control object

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabel("UI Element Tree")
        self.setColumnCount(1)

        # Enable horizontal scrollbar
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollMode(QTreeWidget.ScrollPerPixel)

        # Disable automatic column stretching to allow horizontal scrolling
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(QHeaderView.ResizeToContents)

        # Enable lazy loading
        self.itemExpanded.connect(self._on_item_expanded)
        self.itemClicked.connect(self._on_item_clicked)

        # Store control objects in item data
        self._control_role = Qt.UserRole

    def load_root(self, use_foreground: bool = False):
        """
        Load the root of the UI tree.

        Args:
            use_foreground: If True, use foreground window; otherwise use desktop
        """
        self.clear()

        try:
            if use_foreground:
                root_control = uia_helper.get_foreground_window()
            else:
                root_control = uia_helper.get_root_control()

            if root_control:
                root_item = self._create_tree_item(root_control)
                self.addTopLevelItem(root_item)

                # Add a dummy child to make it expandable
                if self._has_children(root_control):
                    dummy = QTreeWidgetItem()
                    dummy.setText(0, "Loading...")
                    root_item.addChild(dummy)

                root_item.setExpanded(True)
        except Exception as e:
            print(f"Error loading root: {e}")

    def load_from_control(self, control: auto.Control):
        """
        Load the tree with a specific control as root.

        Args:
            control: The control to use as root
        """
        self.clear()

        try:
            if control:
                root_item = self._create_tree_item(control)
                self.addTopLevelItem(root_item)

                # Add a dummy child to make it expandable
                if self._has_children(control):
                    dummy = QTreeWidgetItem()
                    dummy.setText(0, "Loading...")
                    root_item.addChild(dummy)

                root_item.setExpanded(True)
        except Exception as e:
            print(f"Error loading from control: {e}")

    def _create_tree_item(self, control: auto.Control) -> QTreeWidgetItem:
        """Create a tree item from a control."""
        node_data = uia_helper.build_tree_node(control)
        item = QTreeWidgetItem()
        item.setText(0, node_data['display_name'])
        item.setData(0, self._control_role, control)
        return item

    def _has_children(self, control: auto.Control) -> bool:
        """Check if a control has children."""
        try:
            children = uia_helper.walk_children(control)
            return len(children) > 0
        except:
            return False

    def _on_item_expanded(self, item: QTreeWidgetItem):
        """Handle item expansion - load children lazily."""
        # Check if this is the first expansion (has dummy child)
        if item.childCount() == 1:
            first_child = item.child(0)
            if first_child.text(0) == "Loading...":
                # Remove dummy child
                item.removeChild(first_child)

                # Load actual children
                control = item.data(0, self._control_role)
                if control:
                    self._load_children(item, control)

    def _load_children(self, parent_item: QTreeWidgetItem, parent_control: auto.Control):
        """Load children of a control into the tree."""
        try:
            children = uia_helper.walk_children(parent_control)

            for index, child_control in enumerate(children, start=1):
                try:
                    child_item = self._create_tree_item(child_control)
                    # Add index number to display name
                    current_text = child_item.text(0)
                    child_item.setText(0, f"{current_text}[{index}]")
                    parent_item.addChild(child_item)

                    # Add dummy child if this child has children
                    if self._has_children(child_control):
                        dummy = QTreeWidgetItem()
                        dummy.setText(0, "Loading...")
                        child_item.addChild(dummy)
                except Exception as e:
                    print(f"Error creating child item: {e}")
                    continue
        except Exception as e:
            print(f"Error loading children: {e}")

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle item click - emit signal with selected control."""
        control = item.data(0, self._control_role)
        if control:
            self.element_selected.emit(control)

    def select_control(self, control: auto.Control):
        """
        Select a control in the tree, expanding parents as needed.

        Args:
            control: The control to select
        """
        # Find the path from root to this control
        root_item = self.topLevelItem(0)
        if not root_item:
            print("No root item in tree")
            return

        root_control = root_item.data(0, self._control_role)
        if not root_control:
            print("No root control")
            return

        # Get path from root to target
        path = uia_helper.find_control_in_tree(root_control, control)
        if not path:
            print("No path found from root to target")
            return

        print(f"Path length: {len(path)}")
        print(f"Root in tree: {root_control.ControlTypeName} - {root_control.Name}")
        print(f"Root in path: {path[0].ControlTypeName} - {path[0].Name}")

        # Verify path starts with root
        if not self._controls_match(path[0], root_control):
            print("ERROR: Path doesn't start with tree root!")
            return

        if len(path) == 1:
            # Target is the root itself
            self.setCurrentItem(root_item)
            self.scrollToItem(root_item)
            self.element_selected.emit(root_control)
            return

        # Navigate through the tree following the path
        current_item = root_item

        for i in range(1, len(path)):
            target_control = path[i]

            # Expand current item if not expanded
            if not current_item.isExpanded():
                current_item.setExpanded(True)
                # Trigger lazy loading and wait for it to complete
                self._on_item_expanded(current_item)

            # Process pending events to ensure children are loaded
            from PySide6.QtCore import QCoreApplication
            QCoreApplication.processEvents()

            # Find child item matching target control
            found = False
            child_count = current_item.childCount()

            for j in range(child_count):
                child_item = current_item.child(j)
                child_control = child_item.data(0, self._control_role)

                if child_control and self._controls_match(child_control, target_control):
                    current_item = child_item
                    found = True
                    break

            if not found:
                # Can't find the path, select current item and stop
                print(f"Could not find child at level {i}, stopping at current level")
                break

        # Select the final item
        self.setCurrentItem(current_item)

        # Get vertical scrollbar and item position
        v_scrollbar = self.verticalScrollBar()
        item_rect = self.visualItemRect(current_item)
        viewport_height = self.viewport().height()

        # Only scroll vertically if item is not fully visible
        if item_rect.top() < 0:
            # Item is above viewport, scroll up
            index = self.indexFromItem(current_item)
            v_scrollbar.setValue(index.row())
        elif item_rect.bottom() > viewport_height:
            # Item is below viewport, scroll down
            index = self.indexFromItem(current_item)
            v_scrollbar.setValue(index.row())

        # DO NOT touch horizontal scrollbar at all - let user control it manually

        # Get the control for the selected item and emit signal
        selected_control = current_item.data(0, self._control_role)
        if selected_control:
            self.element_selected.emit(selected_control)

        print(f"Selected item: {current_item.text(0)}")

    def _controls_match(self, ctrl1: auto.Control, ctrl2: auto.Control) -> bool:
        """Check if two controls are the same."""
        try:
            # Compare runtime IDs if available
            rid1 = ctrl1.GetRuntimeId()
            rid2 = ctrl2.GetRuntimeId()
            if rid1 and rid2:
                return rid1 == rid2

            # Fallback: compare multiple properties
            return (ctrl1.ControlTypeName == ctrl2.ControlTypeName and
                    ctrl1.Name == ctrl2.Name and
                    ctrl1.AutomationId == ctrl2.AutomationId and
                    ctrl1.ClassName == ctrl2.ClassName)
        except:
            return False

    def refresh(self):
        """Refresh the tree from the current root."""
        root_item = self.topLevelItem(0)
        if root_item:
            # Determine if we're using foreground or desktop
            root_control = root_item.data(0, self._control_role)
            try:
                desktop = uia_helper.get_root_control()
                use_foreground = root_control != desktop
            except:
                use_foreground = False

            self.load_root(use_foreground)
