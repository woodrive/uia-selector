"""UI Automation helper functions for inspecting Windows UI elements."""

import uiautomation as auto
from typing import Dict, List, Any, Optional, Tuple
import ctypes
from ctypes import wintypes, POINTER, c_long, c_wchar_p, byref
from comtypes import GUID, IUnknown, COMMETHOD, HRESULT
import comtypes.client


def _extract_iaccessible_properties(control: auto.Control) -> Dict[str, Any]:
    """
    Extract IAccessible (MSAA) properties through direct COM interface access.
    This captures properties like App, aaRole, aaState that may not be available through patterns.
    """
    msaa_props = {}
    
    try:
        # Try to get IAccessible through oleacc.dll
        oleacc = ctypes.windll.oleacc
        
        # Get native window handle
        hwnd = control.NativeWindowHandle
        if not hwnd:
            return msaa_props
        
        # AccessibleObjectFromWindow
        OBJID_WINDOW = 0x00000000
        IID_IAccessible = GUID('{618736E0-3C3D-11CF-810C-00AA00389B71}')
        
        # Try to get IAccessible object
        try:
            pAcc = POINTER(IUnknown)()
            result = oleacc.AccessibleObjectFromWindow(
                hwnd,
                OBJID_WINDOW,
                byref(IID_IAccessible),
                byref(pAcc)
            )
            
            if result == 0 and pAcc:
                # Successfully got IAccessible
                try:
                    # Query for IAccessible interface
                    from comtypes.gen import Accessibility
                    iacc = pAcc.QueryInterface(Accessibility.IAccessible)
                    
                    if iacc:
                        # Get accRole
                        try:
                            variant_role = iacc.accRole(0)  # CHILDID_SELF = 0
                            if variant_role:
                                msaa_props['aaRole'] = str(variant_role)
                        except:
                            pass
                        
                        # Get accState
                        try:
                            variant_state = iacc.accState(0)
                            if variant_state:
                                msaa_props['aaState'] = str(variant_state)
                        except:
                            pass
                        
                        # Get accName
                        try:
                            name = iacc.accName(0)
                            if name:
                                msaa_props['aaName'] = str(name)
                        except:
                            pass
                        
                        # Get accValue
                        try:
                            value = iacc.accValue(0)
                            if value:
                                msaa_props['aaValue'] = str(value)
                        except:
                            pass
                        
                        # Get accDescription
                        try:
                            desc = iacc.accDescription(0)
                            if desc:
                                msaa_props['aaDescription'] = str(desc)
                        except:
                            pass
                        
                        # Get accDefaultAction
                        try:
                            action = iacc.accDefaultAction(0)
                            if action:
                                msaa_props['aaDefaultAction'] = str(action)
                        except:
                            pass
                        
                        # Get accKeyboardShortcut
                        try:
                            shortcut = iacc.accKeyboardShortcut(0)
                            if shortcut:
                                msaa_props['aaKeyboardShortcut'] = str(shortcut)
                        except:
                            pass
                        
                        # Get accHelp
                        try:
                            help_text = iacc.accHelp(0)
                            if help_text:
                                msaa_props['aaHelp'] = str(help_text)
                        except:
                            pass
                except:
                    pass
        except:
            pass
        
        # Try alternative method: AccessibleObjectFromPoint
        try:
            rect = control.BoundingRectangle
            if rect:
                # Get center point
                x = (rect.left + rect.right) // 2
                y = (rect.top + rect.bottom) // 2
                
                class POINT(ctypes.Structure):
                    _fields_ = [("x", c_long), ("y", c_long)]
                
                point = POINT(x, y)
                pAcc = POINTER(IUnknown)()
                varChild = ctypes.c_int()
                
                result = oleacc.AccessibleObjectFromPoint(
                    point,
                    byref(pAcc),
                    byref(varChild)
                )
                
                if result == 0 and pAcc:
                    try:
                        from comtypes.gen import Accessibility
                        iacc = pAcc.QueryInterface(Accessibility.IAccessible)
                        
                        if iacc:
                            # Extract properties if not already captured
                            if 'aaRole' not in msaa_props:
                                try:
                                    variant_role = iacc.accRole(varChild.value)
                                    if variant_role:
                                        msaa_props['aaRole'] = str(variant_role)
                                except:
                                    pass
                            
                            if 'aaState' not in msaa_props:
                                try:
                                    variant_state = iacc.accState(varChild.value)
                                    if variant_state:
                                        msaa_props['aaState'] = str(variant_state)
                                except:
                                    pass
                    except:
                        pass
        except:
            pass
        
    except Exception as e:
        # Silently fail if MSAA access is not available
        pass
    
    return msaa_props


def _extract_all_control_attributes(control: auto.Control) -> Dict[str, Any]:
    """
    Use deep reflection to extract all possible attributes from control object,
    including properties that may be added dynamically or by custom providers.
    """
    custom_props = {}
    
    try:
        # Get the underlying COM object if available
        if hasattr(control, 'Element'):
            element = control.Element
            
            # Try to enumerate all properties through COM introspection
            try:
                # Get all members of the Element object
                if hasattr(element, '__dict__'):
                    for key, value in element.__dict__.items():
                        if not key.startswith('_') and not callable(value):
                            str_value = str(value)
                            if str_value and str_value != 'None' and len(str_value) < 500:
                                custom_props[f'Element_{key}'] = str_value
            except:
                pass
        
        # Try Python object introspection
        if hasattr(control, '__dict__'):
            for key, value in control.__dict__.items():
                if not key.startswith('_') and not callable(value):
                    str_value = str(value)
                    if str_value and str_value != 'None' and len(str_value) < 500:
                        custom_props[f'Direct_{key}'] = str_value
        
        # Try to access via getattr with common property names
        common_custom_props = [
            'App', 'Application', 'AppName', 'AppId', 'AppVersion',
            'DocumentType', 'FilePath', 'Title', 'Caption',
            'Owner', 'Parent', 'Container', 'Collection',
            'Index', 'Count', 'Length', 'Size',
            'Tag', 'Hint', 'Tooltip', 'StatusText',
            'Category', 'Type', 'Kind', 'Style',
            'Format', 'Pattern', 'Mask', 'Template'
        ]
        
        for prop_name in common_custom_props:
            try:
                value = getattr(control, prop_name, None)
                if value and not callable(value):
                    str_value = str(value)
                    if str_value and str_value != 'None' and len(str_value) < 500:
                        custom_props[prop_name] = str_value
            except:
                pass
    
    except:
        pass
    
    return custom_props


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
    Extract all relevant properties from a control, including custom properties.

    Returns a dict mapping property names to their values.
    """
    properties = {}

    # Basic identification properties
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

    # Position and size
    try:
        rect = control.BoundingRectangle
        properties['BoundingRectangle'] = f"({rect.left}, {rect.top}, {rect.right}, {rect.bottom})"
    except:
        properties['BoundingRectangle'] = ''

    # State properties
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

    # Keyboard properties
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

    # Element properties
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

    # Additional properties
    try:
        properties['Orientation'] = str(control.Orientation)
    except:
        properties['Orientation'] = ''

    try:
        properties['ItemStatus'] = control.ItemStatus
    except:
        properties['ItemStatus'] = ''

    try:
        properties['ItemType'] = control.ItemType
    except:
        properties['ItemType'] = ''

    try:
        properties['IsRequiredForForm'] = str(control.IsRequiredForForm)
    except:
        properties['IsRequiredForForm'] = ''

    try:
        properties['AriaRole'] = control.AriaRole
    except:
        properties['AriaRole'] = ''

    try:
        properties['AriaProperties'] = control.AriaProperties
    except:
        properties['AriaProperties'] = ''

    try:
        properties['ProviderDescription'] = control.ProviderDescription
    except:
        properties['ProviderDescription'] = ''

    try:
        properties['CultureId'] = str(control.CultureId)
    except:
        properties['CultureId'] = ''

    # Try to discover custom and unknown properties through reflection
    try:
        # Get all attributes of the control object
        all_attrs = dir(control)
        
        # Filter out methods, private attributes, and already captured properties
        excluded_prefixes = ('_', 'Get', 'Set', 'Find', 'Show', 'Click', 'SendKeys', 
                           'Wait', 'Capture', 'Drop', 'Refind', 'Exists')
        excluded_patterns = ('Pattern', 'Element')
        known_properties = set(properties.keys())
        
        for attr_name in all_attrs:
            # Skip already captured properties
            if attr_name in known_properties:
                continue
                
            # Skip methods and private attributes
            if attr_name.startswith(excluded_prefixes):
                continue
            
            # Skip pattern-related attributes (already handled separately)
            if any(pattern in attr_name for pattern in excluded_patterns):
                continue
            
            try:
                attr_value = getattr(control, attr_name)
                
                # Only capture non-callable attributes (properties, not methods)
                if not callable(attr_value):
                    # Convert to string for display
                    str_value = str(attr_value)
                    
                    # Only add if it has a meaningful value
                    if str_value and str_value != 'None' and len(str_value) < 500:
                        properties[f'Custom_{attr_name}'] = str_value
            except:
                pass
    except:
        pass

    # Try to get MSAA/IAccessible properties (for legacy accessibility)
    try:
        # Access LegacyIAccessiblePattern for MSAA properties
        legacy_pattern = control.LegacyIAccessiblePattern()
        if legacy_pattern:
            # DefaultAction (like "Press", "Open", etc.)
            try:
                default_action = legacy_pattern.DefaultAction
                if default_action:
                    properties['MSAA_DefaultAction'] = default_action
            except:
                pass
            
            # Description
            try:
                description = legacy_pattern.Description
                if description:
                    properties['MSAA_Description'] = description
            except:
                pass
            
            # Role (MSAA role)
            try:
                role = legacy_pattern.Role
                if role:
                    properties['MSAA_Role'] = str(role)
            except:
                pass
            
            # State (MSAA state flags)
            try:
                state = legacy_pattern.State
                if state:
                    properties['MSAA_State'] = str(state)
            except:
                pass
            
            # Value
            try:
                value = legacy_pattern.Value
                if value:
                    properties['MSAA_Value'] = value
            except:
                pass
            
            # KeyboardShortcut
            try:
                shortcut = legacy_pattern.KeyboardShortcut
                if shortcut:
                    properties['MSAA_KeyboardShortcut'] = shortcut
            except:
                pass
            
            # ChildId
            try:
                child_id = legacy_pattern.ChildId
                if child_id:
                    properties['MSAA_ChildId'] = str(child_id)
            except:
                pass
            
            # Selection
            try:
                selection = legacy_pattern.Selection
                if selection:
                    properties['MSAA_Selection'] = str(selection)
            except:
                pass
    except:
        pass
    
    # Try to access IAccessible properties through comtypes (for aaRole, aaState, etc.)
    try:
        if hasattr(control, 'Element'):
            element = control.Element
            
            # Try to get IAccessible interface
            try:
                import comtypes.client
                from comtypes.gen import Accessibility
                
                # Get IAccessible from LegacyIAccessible pattern
                legacy_pattern = control.LegacyIAccessiblePattern()
                if legacy_pattern:
                    # Try to get the actual IAccessible interface
                    # Note: This requires the element to support MSAA
                    
                    # Get accRole (aaRole)
                    try:
                        role = legacy_pattern.Role
                        if role:
                            properties['aaRole'] = str(role)
                    except:
                        pass
                    
                    # Get accState (aaState)
                    try:
                        state = legacy_pattern.State
                        if state:
                            properties['aaState'] = str(state)
                    except:
                        pass
            except:
                pass
    except:
        pass

    # Try to get custom properties through IUIAutomationElement interface
    try:
        # Access the underlying Element object if available
        if hasattr(control, 'Element'):
            element = control.Element
            
            # Try to get cached property values
            try:
                # CurrentControllerFor
                controller = element.CurrentControllerFor
                if controller:
                    properties['ControllerFor'] = str(controller)
            except:
                pass
            
            try:
                # CurrentDescribedBy
                described_by = element.CurrentDescribedBy
                if described_by:
                    properties['DescribedBy'] = str(described_by)
            except:
                pass
            
            try:
                # CurrentFlowsTo
                flows_to = element.CurrentFlowsTo
                if flows_to:
                    properties['FlowsTo'] = str(flows_to)
            except:
                pass
            
            try:
                # CurrentOptimizeForVisualContent
                optimize = element.CurrentOptimizeForVisualContent
                properties['OptimizeForVisualContent'] = str(optimize)
            except:
                pass
            
            try:
                # CurrentLiveSetting
                live_setting = element.CurrentLiveSetting
                if live_setting:
                    properties['LiveSetting'] = str(live_setting)
            except:
                pass
            
            try:
                # CurrentFlowsFrom
                flows_from = element.CurrentFlowsFrom
                if flows_from:
                    properties['FlowsFrom'] = str(flows_from)
            except:
                pass
            
            try:
                # CurrentIsPeripheral
                is_peripheral = element.CurrentIsPeripheral
                properties['IsPeripheral'] = str(is_peripheral)
            except:
                pass
            
            try:
                # CurrentIsDataValidForForm
                is_valid = element.CurrentIsDataValidForForm
                properties['IsDataValidForForm'] = str(is_valid)
            except:
                pass
            
            try:
                # CurrentFullDescription
                full_desc = element.CurrentFullDescription
                if full_desc:
                    properties['FullDescription'] = full_desc
            except:
                pass
            
            try:
                # CurrentAnnotationTypes
                annotation_types = element.CurrentAnnotationTypes
                if annotation_types:
                    properties['AnnotationTypes'] = str(annotation_types)
            except:
                pass
            
            try:
                # CurrentAnnotationObjects
                annotation_objs = element.CurrentAnnotationObjects
                if annotation_objs:
                    properties['AnnotationObjects'] = str(annotation_objs)
            except:
                pass
            
            try:
                # CurrentLandmarkType
                landmark = element.CurrentLandmarkType
                if landmark:
                    properties['LandmarkType'] = str(landmark)
            except:
                pass
            
            try:
                # CurrentLocalizedLandmarkType
                localized_landmark = element.CurrentLocalizedLandmarkType
                if localized_landmark:
                    properties['LocalizedLandmarkType'] = localized_landmark
            except:
                pass
            
            try:
                # CurrentLevel
                level = element.CurrentLevel
                if level:
                    properties['Level'] = str(level)
            except:
                pass
            
            try:
                # CurrentPositionInSet
                position = element.CurrentPositionInSet
                if position:
                    properties['PositionInSet'] = str(position)
            except:
                pass
            
            try:
                # CurrentSizeOfSet
                size = element.CurrentSizeOfSet
                if size:
                    properties['SizeOfSet'] = str(size)
            except:
                pass
    except:
        pass

    # Pattern availability (show which interaction patterns are supported)
    patterns = []
    pattern_names = [
        'InvokePattern', 'SelectionPattern', 'ValuePattern', 'RangeValuePattern',
        'ScrollPattern', 'ExpandCollapsePattern', 'GridPattern', 'GridItemPattern',
        'MultipleViewPattern', 'WindowPattern', 'SelectionItemPattern', 'DockPattern',
        'TablePattern', 'TableItemPattern', 'TextPattern', 'TogglePattern',
        'TransformPattern', 'ScrollItemPattern', 'LegacyIAccessiblePattern',
        'ItemContainerPattern', 'VirtualizedItemPattern', 'SynchronizedInputPattern',
        'ObjectModelPattern', 'AnnotationPattern', 'TextPattern2', 'StylesPattern',
        'SpreadsheetPattern', 'SpreadsheetItemPattern', 'TransformPattern2',
        'TextChildPattern', 'DragPattern', 'DropTargetPattern', 'TextEditPattern',
        'CustomNavigationPattern'
    ]
    
    for pattern_name in pattern_names:
        try:
            pattern = getattr(control, pattern_name, None)
            if pattern and callable(pattern):
                # Try to call the pattern method to check if it's supported
                pattern_obj = pattern()
                if pattern_obj:
                    patterns.append(pattern_name)
        except:
            pass
    
    if patterns:
        properties['SupportedPatterns'] = ', '.join(patterns)
    else:
        properties['SupportedPatterns'] = ''

    # Deep MSAA/IAccessible property extraction via COM interface
    msaa_deep_props = _extract_iaccessible_properties(control)
    properties.update(msaa_deep_props)
    
    # Deep reflection-based attribute extraction
    custom_attrs = _extract_all_control_attributes(control)
    properties.update(custom_attrs)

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
