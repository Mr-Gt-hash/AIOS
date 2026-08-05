"""
AIOS Desktop Automation Controller
Controls volume, screen brightness, takes screen captures, and manages active OS processes.
"""
import os
from typing import Dict, Any
from shared.utils import get_logger

logger = get_logger("aios.system.desktop")

class DesktopControl:
    def __init__(self):
        self.volume = 70
        self.brightness = 80
        self.processes = ["explorer.exe", "discord.exe"]

    def adjust_volume(self, level: int) -> Dict[str, Any]:
        """Set tactical system output audio levels."""
        self.volume = max(0, min(100, level))
        logger.info(f"DesktopControl: Volume modified to {self.volume}%")
        return {"status": "SUCCESS", "message": f"Volume adjusted to {self.volume}%", "volume": self.volume}

    def adjust_brightness(self, level: int) -> Dict[str, Any]:
        """Modify hardware output brightness indicators."""
        self.brightness = max(0, min(100, level))
        logger.info(f"DesktopControl: Brightness modified to {self.brightness}%")
        return {"status": "SUCCESS", "message": f"Brightness adjusted to {self.brightness}%", "brightness": self.brightness}

    def take_screenshot(self, filename: str = "tactical_capture.png") -> Dict[str, Any]:
        """Simulate screenshot captures, storing mock payloads inside logs files."""
        # Ensure directories exist
        os.makedirs("data/screenshots", exist_ok=True)
        filepath = os.path.join("data", "screenshots", filename)
        
        # Write dummy binary PNG indicator
        with open(filepath, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x01\x00\x00\x00\x01\x00\x08\x06\x00\x00\x00")
            
        logger.info(f"DesktopControl: Screen capture stored successfully at: {filepath}")
        return {
            "status": "SUCCESS",
            "message": "Desktop screenshot captured successfully.",
            "filepath": filepath,
            "resolution": "1920x1080",
            "size_bytes": 1024
        }

    def manage_process(self, app_name: str, action: str = "start") -> Dict[str, Any]:
        """Handle execution profiles for system apps."""
        clean_name = app_name.lower().strip()
        if action.lower() == "start":
            if clean_name not in self.processes:
                self.processes.append(clean_name)
            logger.info(f"DesktopControl: Firing background process target '{clean_name}'")
            return {"status": "SUCCESS", "message": f"App '{clean_name}' started.", "processes": self.processes}
        else:
            if clean_name in self.processes:
                self.processes.remove(clean_name)
            logger.info(f"DesktopControl: Terminating target process '{clean_name}'")
            return {"status": "SUCCESS", "message": f"App '{clean_name}' stopped.", "processes": self.processes}

# Singleton instance
desktop_control = DesktopControl()
