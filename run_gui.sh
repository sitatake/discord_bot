#!/bin/bash
export TCL_LIBRARY=/opt/homebrew/opt/tcl-tk/lib/tcl9.0
export TK_LIBRARY=/opt/homebrew/opt/tcl-tk/lib/tk9.0
export DYLD_LIBRARY_PATH=/opt/homebrew/opt/tcl-tk/lib:$DYLD_LIBRARY_PATH

source .venv/bin/activate
python gui.py
