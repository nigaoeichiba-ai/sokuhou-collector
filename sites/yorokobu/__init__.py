# the content files that carry product data live outside the public repository: on the owner's PC the work copy is filled from the private master here (privatecontent.py)
import sys as _sys

if "sites.yorokobu.privatecontent" not in getattr(_sys, "orig_argv", []):     # run as a command it syncs by itself (and runpy would warn about an already imported module)
    from sites.yorokobu import privatecontent as _privatecontent

    _privatecontent.auto_sync()
