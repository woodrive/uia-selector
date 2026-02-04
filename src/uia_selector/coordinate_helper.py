"""Coordinate conversion helper for handling DPI scaling and coordinate systems."""

import ctypes
from ctypes import wintypes
from PySide6.QtCore import QPoint
from PySide6.QtGui import QScreen
import uiautomation as auto


class CoordinateHelper:
    """Helper class for coordinate conversions between different systems."""
    
    def __init__(self):
        # Windows API for DPI awareness
        self._user32 = ctypes.windll.user32
        self._shcore = ctypes.windll.shcore if hasattr(ctypes.windll, 'shcore') else None
        
        # Get DPI scaling factor
        self._dpi_scale = self._get_dpi_scaling_factor()
        
    def _get_dpi_scaling_factor(self) -> float:
        """Get the DPI scaling factor for the primary monitor."""
        try:
            # Try to get DPI awareness first
            if self._shcore:
                # Get DPI for primary monitor
                hdc = self._user32.GetDC(0)
                dpi = self._shcore.GetDpiForMonitor(
                    self._user32.MonitorFromPoint(0, 0, 1),  # MONITOR_DEFAULTTOPRIMARY
                    0,  # MDT_EFFECTIVE_DPI
                    ctypes.byref(ctypes.c_uint()),
                    ctypes.byref(ctypes.c_uint())
                )
                self._user32.ReleaseDC(0, hdc)
                
                if dpi == 0:  # S_OK
                    # Successfully got DPI, convert to scale factor
                    effective_dpi = ctypes.c_uint()
                    self._shcore.GetDpiForMonitor(
                        self._user32.MonitorFromPoint(0, 0, 1),
                        0,
                        ctypes.byref(effective_dpi),
                        ctypes.byref(ctypes.c_uint())
                    )
                    return effective_dpi.value / 96.0  # 96 DPI is 100% scaling
            
            # Fallback: use system metrics
            dpi_x = self._user32.GetDeviceCaps(self._user32.GetDC(0), 88)  # LOGPIXELSX
            return dpi_x / 96.0
            
        except Exception:
            # Default to 1.0 if we can't determine DPI
            return 1.0
    
    def qt_to_screen_coordinates(self, point: QPoint) -> tuple[int, int]:
        """
        Convert Qt logical coordinates to screen physical coordinates.
        
        Args:
            point: QPoint with Qt logical coordinates
            
        Returns:
            Tuple of (x, y) screen coordinates
        """
        # Qt coordinates are already in screen coordinates on Windows
        # But we need to account for DPI scaling
        x = int(point.x() * self._dpi_scale)
        y = int(point.y() * self._dpi_scale)
        return (x, y)
    
    def screen_to_qt_coordinates(self, x: int, y: int) -> QPoint:
        """
        Convert screen physical coordinates to Qt logical coordinates.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            
        Returns:
            QPoint with Qt logical coordinates
        """
        qt_x = int(x / self._dpi_scale)
        qt_y = int(y / self._dpi_scale)
        return QPoint(qt_x, qt_y)
    
    def adjust_bounding_rectangle(self, rect) -> tuple[int, int, int, int]:
        """
        Adjust bounding rectangle coordinates for DPI scaling.
        
        Args:
            rect: UIA bounding rectangle object with left, top, right, bottom attributes
            
        Returns:
            Tuple of (left, top, width, height) in Qt coordinates
        """
        left = int(rect.left / self._dpi_scale)
        top = int(rect.top / self._dpi_scale)
        width = int((rect.right - rect.left) / self._dpi_scale)
        height = int((rect.bottom - rect.top) / self._dpi_scale)
        return (left, top, width, height)
    
    def get_dpi_scale_factor(self) -> float:
        """Get the current DPI scaling factor."""
        return self._dpi_scale


# Global instance
_coordinate_helper = CoordinateHelper()


def get_coordinate_helper() -> CoordinateHelper:
    """Get the global coordinate helper instance."""
    return _coordinate_helper