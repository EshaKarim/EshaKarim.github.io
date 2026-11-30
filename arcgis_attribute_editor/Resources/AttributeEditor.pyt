# -*- coding: utf-8 -*-
"""
ArcGIS Pro Python toolbox that launches the Attribute Editor in its own window.

The editor is a Tkinter application.  Tkinter must not run inside the
ArcGIS Pro process, so this tool starts it as a separate process using the
same Python environment ArcGIS Pro is using (arcgispro-py3 or a clone).
"""
import os
import subprocess
import sys

import arcpy

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "attribute_editor.py")


def find_python():
    """Locate pythonw.exe / python.exe of the active ArcGIS Pro environment."""
    candidates = []
    for base in (sys.prefix, sys.exec_prefix):
        candidates += [os.path.join(base, "pythonw.exe"), os.path.join(base, "python.exe")]
    try:
        install = arcpy.GetInstallInfo()["InstallDir"]
        env = os.path.join(install, "bin", "Python", "envs", "arcgispro-py3")
        candidates += [os.path.join(env, "pythonw.exe"), os.path.join(env, "python.exe")]
    except Exception:
        pass
    if os.path.basename(sys.executable).lower().startswith("python"):
        candidates.append(sys.executable)
    for c in candidates:
        if os.path.isfile(c):
            return c
    raise RuntimeError("Could not find the ArcGIS Pro Python executable.")


class Toolbox(object):
    def __init__(self):
        self.label = "Attribute Editor"
        self.alias = "attributeeditor"
        self.tools = [LaunchAttributeEditor]


class LaunchAttributeEditor(object):
    def __init__(self):
        self.label = "Launch Attribute Editor"
        self.description = ("Opens a record-by-record attribute editor with live map preview "
                            "for any feature class, table, or shapefile. Leave the input empty "
                            "to browse for a geodatabase.")
        self.canRunInBackground = False

    def getParameterInfo(self):
        p = arcpy.Parameter(
            displayName="Feature class, table or layer (optional - leave empty to browse)",
            name="in_dataset",
            datatype=["DEFeatureClass", "DEShapeFile", "DETable", "GPFeatureLayer", "GPTableView"],
            parameterType="Optional",
            direction="Input")
        return [p]

    def isLicensed(self):
        return True

    def execute(self, parameters, messages):
        if not os.path.isfile(SCRIPT):
            raise RuntimeError(f"attribute_editor.py not found next to the toolbox: {SCRIPT}")
        py = find_python()
        args = [py, SCRIPT]
        value = parameters[0].valueAsText
        if value:
            try:
                path = arcpy.Describe(value).catalogPath  # resolve layers to their data
            except Exception:
                path = value
            args.append(path)
            messages.addMessage(f"Dataset: {path}")
        flags = 0
        if os.name == "nt":
            flags = subprocess.CREATE_NEW_PROCESS_GROUP
            if not os.path.basename(py).lower().startswith("pythonw"):
                flags |= getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        subprocess.Popen(
            args,
            creationflags=flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=HERE,
        )
        messages.addMessage("Attribute Editor launched in a separate window "
                            "(it can take a few seconds to appear).")
