"""GENERATED from spec/tools.json by tools/generate_tools.py - do not edit by hand.

The tool profiles of the tool head as data (standard library only).
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
"""
from __future__ import annotations

TOOLS: tuple[dict, ...] = tuple([
    {
        "id": 0,
        "name": "SOLDERING_IRON",
        "title": "Soldering Iron",
        "display_name": "T12 Soldering Station",
        "short_name": "Soldering Iron",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 150,
        "default": 320,
        "maximum": 445,
        "unit": "°C",
        "metric": "TIP TEMP",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "Thermal PID Control",
            "ADC Thermocouple Reader",
            "Solder Wire Feeder",
            "Watchdog Safety Cutoff"
        ]
    },
    {
        "id": 1,
        "name": "PASTE_DISPENSER",
        "title": "Paste Dispenser",
        "display_name": "SMT Solder Paste Dispenser",
        "short_name": "Paste Dispenser",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 0.1,
        "default": 1.5,
        "maximum": 10,
        "unit": "mm/s",
        "metric": "DISPENSE RATE",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Stepper Feed Control",
            "Direction Reversal"
        ]
    },
    {
        "id": 2,
        "name": "LIQUID_DISPENSER",
        "title": "Liquid Dispenser",
        "display_name": "Thermal Paste / Liquid Dispenser",
        "short_name": "Liquid Dispenser",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 0.5,
        "default": 5,
        "maximum": 50,
        "unit": "µL/s",
        "metric": "FLOW RATE",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Stepper Feed Control",
            "Direction Reversal"
        ]
    },
    {
        "id": 3,
        "name": "SCREWDRIVER",
        "title": "Screwdriver",
        "display_name": "Smart Electric Screwdriver",
        "short_name": "Screwdriver",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 1,
        "default": 12,
        "maximum": 35,
        "unit": "N·cm",
        "metric": "TORQUE LIMIT",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Reversible Drive",
            "Stepper Rotation"
        ]
    },
    {
        "id": 4,
        "name": "VACUUM_PICKUP",
        "title": "Vacuum Pickup",
        "display_name": "Vacuum / Pneumatic Gripper",
        "short_name": "Vacuum Pickup",
        "kind": "telemetry",
        "category": "Shipped (v0.0)",
        "minimum": -90,
        "default": -65,
        "maximum": 0,
        "unit": "kPa",
        "metric": "VACUUM LEVEL",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Part Detect Feedback",
            "Pressure Reading (ADC)"
        ]
    },
    {
        "id": 5,
        "name": "DRILL",
        "title": "Drill",
        "display_name": "Drill / PCB Spindle (BL4260)",
        "short_name": "Drill",
        "kind": "actuator",
        "category": "Shipped (v0.0)",
        "minimum": 1000,
        "default": 12000,
        "maximum": 24000,
        "unit": "RPM",
        "metric": "SPINDLE SPEED",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "Dynamic Braking",
            "Tachometer Reading",
            "Direction Switch",
            "Dedicated Brake Line"
        ]
    },
    {
        "id": 6,
        "name": "GRIPPER_GIMBAL",
        "title": "Gripper (Gimbal)",
        "display_name": "Gimbal Gripper",
        "short_name": "Gripper (Gimbal)",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 0.2,
        "default": 3.5,
        "maximum": 15,
        "unit": "N",
        "metric": "GRIP FORCE",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Stepper Drive"
        ]
    },
    {
        "id": 7,
        "name": "GRIPPER_NEMA",
        "title": "Gripper (NEMA)",
        "display_name": "NEMA Heavy-Duty Gripper",
        "short_name": "Gripper (NEMA)",
        "kind": "motion",
        "category": "Shipped (v0.0)",
        "minimum": 0,
        "default": 80,
        "maximum": 100,
        "unit": "%",
        "metric": "CLAMP POSITION",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Stepper Drive"
        ]
    },
    {
        "id": 8,
        "name": "AOI_INSPECTION",
        "title": "AOI Inspection",
        "display_name": "AOI Camera Inspection Ring",
        "short_name": "AOI Inspection",
        "kind": "telemetry",
        "category": "Shipped (v0.0)",
        "minimum": 0,
        "default": 100,
        "maximum": 100,
        "unit": "%",
        "metric": "FLASH POWER",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Stroboscopic Pulse (1 to 500 ms)",
            "RGB Ring Colour",
            "Endstop Input"
        ]
    },
    {
        "id": 9,
        "name": "LASER_ENGRAVER",
        "title": "Laser Engraver",
        "display_name": "Engraving Laser Diode (10W)",
        "short_name": "Laser Engraver",
        "kind": "actuator",
        "category": "Shipped (v0.0)",
        "minimum": 0,
        "default": 0,
        "maximum": 100,
        "unit": "%",
        "metric": "LASER POWER",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "Communication Watchdog Cutoff",
            "PWM Power Scale",
            "Safety Interlock Output"
        ]
    },
    {
        "id": 10,
        "name": "PRINTER_3D",
        "title": "3D Printer",
        "display_name": "3D Printing Hotend",
        "short_name": "3D Printer",
        "kind": "actuator",
        "category": "Shipped (v0.0)",
        "minimum": 20,
        "default": 215,
        "maximum": 310,
        "unit": "°C",
        "metric": "NOZZLE TEMP",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "PID Nozzle Control",
            "25kHz 4-Wire Fan Control",
            "Extruder Stepper Integration",
            "Thermal Runaway Protection"
        ]
    },
    {
        "id": 11,
        "name": "SCAN_PROBE",
        "title": "Scan Probe",
        "display_name": "3D Scanner Contact Probe",
        "short_name": "Scan Probe",
        "kind": "telemetry",
        "category": "Shipped (v0.0)",
        "minimum": 0,
        "default": 0,
        "maximum": 99999,
        "unit": "pts",
        "metric": "TRIGGER COUNT",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Hardware Interrupt Input",
            "Debounce Filter",
            "Impact Counter"
        ]
    },
    {
        "id": 12,
        "name": "SMT_PICKPLACE",
        "title": "SMT Pick & Place",
        "display_name": "SMT Pick & Place Head",
        "short_name": "SMT Pick & Place",
        "kind": "motion",
        "category": "Expansion (v0.1)",
        "minimum": -180,
        "default": 0,
        "maximum": 180,
        "unit": "°",
        "metric": "A-AXIS ANGLE",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Rotary A-Axis Stepper"
        ]
    },
    {
        "id": 13,
        "name": "ELECTROMAGNET",
        "title": "Electromagnet",
        "display_name": "Heavy-Duty Electromagnet",
        "short_name": "Electromagnet",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 0,
        "default": 50,
        "maximum": 100,
        "unit": "%",
        "metric": "COIL (ABOVE 0 = ON)",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "On/Off Coil Drive",
            "Optional Release on Communication Loss"
        ]
    },
    {
        "id": 14,
        "name": "SPOT_WELDER",
        "title": "Spot Welder",
        "display_name": "Spot Welder Head",
        "short_name": "Spot Welder",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 1,
        "default": 15,
        "maximum": 2000,
        "unit": "ms",
        "metric": "PULSE TIME",
        "watchdog_ms": None,
        "expansion_board": "recommended",
        "features": [
            "Timed Weld Pulse",
            "Contact Safety Gating"
        ]
    },
    {
        "id": 15,
        "name": "CONFORMAL_COATING",
        "title": "Conformal Coating",
        "display_name": "Conformal Coating Airbrush",
        "short_name": "Conformal Coating",
        "kind": "external",
        "category": "Expansion (v0.1)",
        "minimum": 5,
        "default": 25,
        "maximum": 60,
        "unit": "PSI",
        "metric": "ATOMIZER AIR",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Tool Identification Only"
        ]
    },
    {
        "id": 16,
        "name": "VACUUM_GRIPPER_LG",
        "title": "Vacuum Gripper (LG)",
        "display_name": "Large Vacuum Suction Array",
        "short_name": "Vacuum Gripper (LG)",
        "kind": "motion",
        "category": "Expansion (v0.1)",
        "minimum": -95,
        "default": -80,
        "maximum": 0,
        "unit": "kPa",
        "metric": "PANEL VACUUM",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Shared Stepper Motion"
        ]
    },
    {
        "id": 17,
        "name": "FLYING_PROBE",
        "title": "Flying Probe",
        "display_name": "Functional Flying-Probe Tester",
        "short_name": "Flying Probe",
        "kind": "telemetry",
        "category": "Expansion (v0.1)",
        "minimum": 0,
        "default": 3.3,
        "maximum": 36,
        "unit": "V",
        "metric": "MEASURED VOLT",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "16-bit ADC (expansion board)",
            "Voltage Reading"
        ]
    },
    {
        "id": 18,
        "name": "UV_CURING",
        "title": "UV Curing",
        "display_name": "UV Curing Lamp Head",
        "short_name": "UV Curing",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 0,
        "default": 80,
        "maximum": 100,
        "unit": "%",
        "metric": "UV INTENSITY",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "PWM Intensity",
            "Communication Watchdog Cutoff"
        ]
    },
    {
        "id": 19,
        "name": "HOTAIR_REWORK",
        "title": "Hot Air Rework",
        "display_name": "Hot Air Rework Nozzle",
        "short_name": "Hot Air Rework",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 100,
        "default": 350,
        "maximum": 445,
        "unit": "°C",
        "metric": "AIR TEMP",
        "watchdog_ms": 250,
        "expansion_board": "none",
        "features": [
            "PID Temperature Hold",
            "Airflow Rate Regulation"
        ]
    },
    {
        "id": 20,
        "name": "PRESSFIT_INSERTER",
        "title": "Press-Fit Inserter",
        "display_name": "Pneumatic Press-Fit Inserter",
        "short_name": "Press-Fit Inserter",
        "kind": "external",
        "category": "Expansion (v0.1)",
        "minimum": 10,
        "default": 250,
        "maximum": 1000,
        "unit": "N",
        "metric": "PRESS FORCE",
        "watchdog_ms": None,
        "expansion_board": "none",
        "features": [
            "Tool Identification Only"
        ]
    },
    {
        "id": 21,
        "name": "CRIMPING_ACTUATOR",
        "title": "Crimping Actuator",
        "display_name": "Wire Stripper & Crimper",
        "short_name": "Crimping Actuator",
        "kind": "motion",
        "category": "Expansion (v0.1)",
        "minimum": 0.5,
        "default": 4.2,
        "maximum": 8,
        "unit": "mm",
        "metric": "CRIMP CYCLE",
        "watchdog_ms": None,
        "expansion_board": "required",
        "features": [
            "Expansion Stepper Driver (10 A design aim)",
            "DIAG0 Stall Input"
        ]
    },
    {
        "id": 22,
        "name": "THERMAL_INSPECTION",
        "title": "Thermal Inspection",
        "display_name": "PCB Thermal Inspection (MLX90640)",
        "short_name": "Thermal Inspection",
        "kind": "telemetry",
        "category": "Expansion (v0.1)",
        "minimum": 15,
        "default": 45,
        "maximum": 150,
        "unit": "°C",
        "metric": "MAX BOARD TEMP",
        "watchdog_ms": None,
        "expansion_board": "required",
        "features": [
            "32x24 IR Matrix Heatmap"
        ]
    },
    {
        "id": 23,
        "name": "PASTE_JETTING",
        "title": "Paste Jetting",
        "display_name": "Solder Paste Jetting Valve",
        "short_name": "Paste Jetting",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 10,
        "default": 150,
        "maximum": 255,
        "unit": "Hz",
        "metric": "JET FREQ",
        "watchdog_ms": None,
        "expansion_board": "required",
        "features": [
            "Sub-millisecond Local PWM"
        ]
    },
    {
        "id": 24,
        "name": "ULTRASONIC_WELDER",
        "title": "Ultrasonic Welder",
        "display_name": "Ultrasonic Plastic Welder",
        "short_name": "Ultrasonic Welder",
        "kind": "actuator",
        "category": "Expansion (v0.1)",
        "minimum": 50,
        "default": 400,
        "maximum": 2000,
        "unit": "ms",
        "metric": "WELD TIME",
        "watchdog_ms": None,
        "expansion_board": "recommended",
        "features": [
            "Timed Weld Pulse"
        ]
    }
])

TOOL_NAMES: dict[int, str] = {tool["id"]: tool["short_name"] for tool in TOOLS}
TOOL_KINDS: dict[int, str] = {tool["id"]: tool["kind"] for tool in TOOLS}


def tool_by_id(tool_id: int) -> dict | None:
    """The profile of a tool identifier, or None for an identifier that is no tool."""
    for tool in TOOLS:
        if tool["id"] == tool_id:
            return tool
    return None
