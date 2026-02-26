"""Property panel widget for displaying UI element properties."""

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
from PySide6.QtCore import Qt
import uiautomation as auto
from . import uia_helper


class PropertyPanel(QTableWidget):
    """Table widget for displaying element properties."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(2)
        self.setHorizontalHeaderLabels(["Property", "Value"])

        # Configure table appearance
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.setAlternatingRowColors(True)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.setSelectionBehavior(QTableWidget.SelectRows)

    def display_properties(self, control: auto.Control):
        """
        Display properties of the given control.

        Args:
            control: The UI Automation control to display properties for
        """
        self.clearContents()
        self.setRowCount(0)

        if not control:
            return

        try:
            properties = uia_helper.get_control_properties(control)

            # Define property display order (grouped by category)
            property_order = [
                # Basic identification
                'ControlType',
                'ClassName',
                'Name',
                'AutomationId',
                'LocalizedControlType',
                'FrameworkId',
                'NativeWindowHandle',
                'RuntimeId',
                'ProcessId',
                
                # Position and size
                'BoundingRectangle',
                
                # State properties
                'IsEnabled',
                'IsOffscreen',
                'IsKeyboardFocusable',
                'HasKeyboardFocus',
                'IsContentElement',
                'IsControlElement',
                'IsPassword',
                'IsRequiredForForm',
                'IsDataValidForForm',
                'IsPeripheral',
                
                # Keyboard properties
                'AcceleratorKey',
                'AccessKey',
                'HelpText',
                
                # Additional standard properties
                'Orientation',
                'ItemStatus',
                'ItemType',
                'AriaRole',
                'AriaProperties',
                'ProviderDescription',
                'CultureId',
                'FullDescription',
                
                # Hierarchical and relational properties
                'Level',
                'PositionInSet',
                'SizeOfSet',
                'ControllerFor',
                'DescribedBy',
                'FlowsTo',
                'FlowsFrom',
                'LandmarkType',
                'LocalizedLandmarkType',
                
                # Annotation properties
                'AnnotationTypes',
                'AnnotationObjects',
                
                # Visual optimization
                'OptimizeForVisualContent',
                'LiveSetting',
                
                # MSAA/IAccessible properties (legacy accessibility)
                'MSAA_Role',
                'MSAA_State',
                'MSAA_DefaultAction',
                'MSAA_Description',
                'MSAA_Value',
                'MSAA_KeyboardShortcut',
                'MSAA_ChildId',
                'MSAA_Selection',
                'aaRole',
                'aaState',
                'aaName',
                'aaValue',
                'aaDescription',
                'aaDefaultAction',
                'aaKeyboardShortcut',
                'aaHelp',
                
                # Common custom properties
                'App',
                'Application',
                'AppName',
                'AppId',
                
                # Supported patterns (should be last)
                'SupportedPatterns',
            ]

            # Add properties in order
            row = 0
            for prop_name in property_order:
                if prop_name in properties:
                    value = properties[prop_name]
                    if value or value == 0 or value == False:  # Include empty strings but not None
                        self._add_property_row(row, prop_name, str(value))
                        row += 1

            # Add any remaining properties not in the order list
            for prop_name, value in properties.items():
                if prop_name not in property_order:
                    if value or value == 0 or value == False:
                        self._add_property_row(row, prop_name, str(value))
                        row += 1

        except Exception as e:
            print(f"Error displaying properties: {e}")

    def _add_property_row(self, row: int, name: str, value: str):
        """Add a property row to the table."""
        self.insertRow(row)

        # Property name (bold)
        name_item = QTableWidgetItem(name)
        name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
        font = name_item.font()
        font.setBold(True)
        name_item.setFont(font)
        self.setItem(row, 0, name_item)

        # Property value
        value_item = QTableWidgetItem(value)
        value_item.setFlags(value_item.flags() & ~Qt.ItemIsEditable)
        self.setItem(row, 1, value_item)

    def clear_properties(self):
        """Clear all properties from the table."""
        self.clearContents()
        self.setRowCount(0)
