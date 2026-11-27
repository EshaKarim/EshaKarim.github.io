# -*- coding: utf-8 -*-
"""
Attribute Editor — ArcGIS Pro Python Toolbox (.pyt)

Launches the standalone Tkinter Attribute Editor (`attribute_editor.py`) in its
own detached process using the active ArcGIS Pro Python environment
(`arcgispro-py3` or an active clone), because Tkinter cannot run safely inside
the ArcGIS Pro GUI process.

Author: Esha Karim
"""

import os
import subprocess
import sys

import arcpy

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "attribute_editor.py")


def find_python():
    """Locate pythonw.exe / python.exe for the active ArcGIS Pro environment."""
    candidates = []
    for base in (sys.prefix, sys.exec_prefix):
        candidates.extend([
            os.path.join(base, "pythonw.exe"),
            os.path.join(base, "python.exe"),
        ])
    try:
        install = arcpy.GetInstallInfo()["InstallDir"]
        env = os.path.join(install, "bin", "Python", "envs", "arcgispro-py3")
        candidates.extend([
            os.path.join(env, "pythonw.exe"),
            os.path.join(env, "python.exe"),
        ])
    except Exception:
        pass
    if os.path.basename(sys.executable).lower().startswith("python"):
        candidates.append(sys.executable)
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    raise RuntimeError("Could not locate the ArcGIS Pro Python executable.")


class Toolbox:
    def __init__(self):
        self.label = "Attribute Editor"
        self.alias = "attributeeditor"
        self.tools = [LaunchAttributeEditor]


class LaunchAttributeEditor:
    def __init__(self):
        self.label = "Launch Attribute Editor"
        self.description = (
            "Opens a standalone, record-by-record attribute editor for any feature "
            "class or table. Leave the input empty to browse for a geodatabase."
        )
        self.canRunInBackground = False

    def getParameterInfo(self):
        param = arcpy.Parameter(
            displayName="Feature class, table or layer (optional — leave empty to browse)",
            name="in_dataset",
            datatype=["DEFeatureClass", "DETable", "GPFeatureLayer", "GPTableView"],
            parameterType="Optional",
            direction="Input",
        )
        return [param]

    def isLicensed(self):
        return True

    def execute(self, parameters, messages):
        if not os.path.isfile(SCRIPT):
            raise RuntimeError(
                f"attribute_editor.py was not found next to the toolbox: {SCRIPT}"
            )

        args = [find_python(), SCRIPT]
        value = parameters[0].valueAsText
        if value:
            try:
                # Resolve map layers / table views to their underlying dataset path
                path = arcpy.Describe(value).catalogPath
            except Exception:
                path = value
            args.append(path)
            messages.addMessage(f"Opening dataset: {path}")

        flags = 0
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

        subprocess.Popen(args, creationflags=flags, close_fds=True, cwd=HERE)
        messages.addMessage(
            "Attribute Editor launched in a separate window "
            "(it may take a few seconds to appear while ArcPy initialises)."
        )
