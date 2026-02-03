"""UI Automation helper functions for inspecting Windows UI elements."""

import uiautomation as auto
from typing import Dict, List, Any, Optional, Tuple


def get_root_control() -> auto.Control:
    """Get the desktop root control."""
    return auto.GetRootControl()


def get_foreground_window() -> auto.Control:
    """Get the foreground (active) window control."""
    return auto.GetForegroundControl()


def build_tree_node(control: auto.Control) -> Dict[str, Any]:
    """
    Create tree node data from a control.

    Returns a dict with:
        - display_name: String to display in tree (e.g., "Button 设置")
        - control: The Control object
        - control_type: Control type name
        - name: Control name
    """
    control_type = control.ControlTypeName
    name = control.Name

    # Format: "ControlType Name"
    if name:
        display_name = f"{control_type} {name}"
    else:
        display_name = control_type

    return {
        'display_name': display_name,
        'control': control,
        'control_type': control_type,
        'name': name
    }


def get_control_properties(control: auto.Control) -> Dict[str, Any]:
    """
    Extract all relevant properties from a control.

    Returns a dict mapping property names to their values.
    """
    properties = {}

    try:
        properties['ControlType'] = control.ControlTypeName
    except:
        properties['ControlType'] = 'Unknown'

    try:
        properties['ClassName'] = control.ClassName
    except:
        properties['ClassName'] = ''

    try:
        properties['Name'] = control.Name
    except:
        properties['Name'] = ''

    try:
        properties['AutomationId'] = control.AutomationId
    except:
        properties['AutomationId'] = ''

    try:
        properties['FrameworkId'] = control.FrameworkId
    except:
        properties['FrameworkId'] = ''

    try:
        properties['ProcessId'] = control.ProcessId
    except:
        properties['ProcessId'] = ''

    try:
        properties['NativeWindowHandle'] = control.NativeWindowHandle
    except:
        properties['NativeWindowHandle'] = ''

    try:
        rect = control.BoundingRectangle
        properties['BoundingRectangle'] = f"({rect.left}, {rect.top}, {rect.right}, {rect.bottom})"
    except:
        properties['BoundingRectangle'] = ''

    try:
        properties['IsEnabled'] = str(control.IsEnabled)
    except:
        properties['IsEnabled'] = ''

    try:
        properties['IsOffscreen'] = str(control.IsOffscreen)
    except:
        properties['IsOffscreen'] = ''

    try:
        properties['IsKeyboardFocusable'] = str(control.IsKeyboardFocusable)
    except:
        properties['IsKeyboardFocusable'] = ''

    try:
        properties['HasKeyboardFocus'] = str(control.HasKeyboardFocus)
    except:
        properties['HasKeyboardFocus'] = ''

    try:
        properties['AcceleratorKey'] = control.AcceleratorKey
    except:
        properties['AcceleratorKey'] = ''

    try:
        properties['AccessKey'] = control.AccessKey
    except:
        properties['AccessKey'] = ''

    try:
        properties['HelpText'] = control.HelpText
    except:
        properties['HelpText'] = ''

    try:
        properties['IsContentElement'] = str(control.IsContentElement)
    except:
        properties['IsContentElement'] = ''

    try:
        properties['IsControlElement'] = str(control.IsControlElement)
    except:
        properties['IsControlElement'] = ''

    try:
        properties['IsPassword'] = str(control.IsPassword)
    except:
        properties['IsPassword'] = ''

    try:
        properties['LocalizedControlType'] = control.LocalizedControlType
    except:
        properties['LocalizedControlType'] = ''

    try:
        runtime_id = control.GetRuntimeId()
        properties['RuntimeId'] = str(runtime_id) if runtime_id else ''
    except:
        properties['RuntimeId'] = ''

    return properties


def walk_children(control: auto.Control, max_depth: int = 1) -> List[auto.Control]:
    """
    Get immediate children of a control.

    Args:
        control: Parent control
        max_depth: Maximum depth to traverse (1 = immediate children only)

    Returns:
        List of child controls
    """
    children = []
    try:
        child = control.GetFirstChildControl()
        while child:
            children.append(child)
            child = child.GetNextSiblingControl()
    except:
        pass

    return children


def build_selector_path(control: auto.Control) -> List[Dict[str, List[Tuple[str, str]]]]:
    """
    Build selector path from root to the given control.

    Returns a list of dicts in the format:
    [
        {'wnd': [('AutomationId', 'WorkbenchView'), ('Text', 'Window Title')]},
        {'ctrl': [('AutomationId', 'SomeControl'), ('ControlType', 'Button')]},
        ...
    ]
    """
    path = []
    current = control

    # Build path from control to root
    controls_to_root = []
    while current:
        controls_to_root.append(current)
        try:
            parent = current.GetParentControl()
            if not parent or parent == current:
                break
            current = parent
        except:
            break

    # Reverse to get root to control
    controls_to_root.reverse()

    # Build selector for each control
    for i, ctrl in enumerate(controls_to_root):
        selector_items = []

        # Determine if this is a window or control
        is_window = False
        try:
            # Windows typically have NativeWindowHandle
            if ctrl.NativeWindowHandle and i < 3:  # First few levels are usually windows
                is_window = True
        except:
            pass

        # Add AutomationId if available
        try:
            automation_id = ctrl.AutomationId
            if automation_id:
                selector_items.append(('AutomationId', automation_id))
        except:
            pass

        # Add ControlType
        try:
            control_type = ctrl.ControlTypeName
            if control_type:
                selector_items.append(('ControlType', control_type))
        except:
            pass

        # Add ClassName if available
        try:
            class_name = ctrl.ClassName
            if class_name:
                selector_items.append(('ClassName', class_name))
        except:
            pass

        # Add Name/Text if available
        try:
            name = ctrl.Name
            if name:
                key = 'Text' if is_window else 'Name'
                selector_items.append((key, name))
        except:
            pass

        # Only add to path if we have selector items
        if selector_items:
            key = 'wnd' if is_window else 'ctrl'
            path.append({key: selector_items})

    return path


def get_control_at_point(x: int, y: int) -> Optional[auto.Control]:
    """
    Get the UI control at the specified screen coordinates.

    Args:
        x: Screen X coordinate
        y: Screen Y coordinate

    Returns:
        Control at the point, or None if not found
    """
    try:
        control = auto.ControlFromPoint(x, y)
        return control
    except:
        return None


def find_control_in_tree(root: auto.Control, target: auto.Control) -> List[auto.Control]:
    """
    Find the path from root to target control in the tree.

    Returns:
        List of controls from root to target (inclusive)
    """
    # Build path from target to root
    path = []
    current = target

    # Helper function to compare controls
    def controls_equal(ctrl1, ctrl2):
        try:
            # Try RuntimeId first (most reliable)
            rid1 = ctrl1.GetRuntimeId()
            rid2 = ctrl2.GetRuntimeId()
            if rid1 and rid2:
                return rid1 == rid2

            # Fallback to multiple property comparison
            return (ctrl1.ControlTypeName == ctrl2.ControlTypeName and
                    ctrl1.Name == ctrl2.Name and
                    ctrl1.AutomationId == ctrl2.AutomationId and
                    ctrl1.ClassName == ctrl2.ClassName)
        except:
            return False

    while current:
        path.append(current)

        # Check if we reached the root
        if controls_equal(current, root):
            break

        try:
            parent = current.GetParentControl()
            if not parent or controls_equal(parent, current):
                break
            current = parent
        except:
            break

    # Reverse to get root to target
    path.reverse()

    # Verify the path starts with root
    if path and not controls_equal(path[0], root):
        print(f"Warning: Path doesn't start with root. Path[0]: {path[0].ControlTypeName}, Root: {root.ControlTypeName}")
        # Try to find root in the path
        for i, ctrl in enumerate(path):
            if controls_equal(ctrl, root):
                path = path[i:]
                break

    return path
