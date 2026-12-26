"""GENESIS AI-first entry point; old desktop is a separate reference mode."""
import sys

if __name__ == "__main__":
    if "--legacy" in sys.argv or "--release-check" in sys.argv:
        if "--legacy" in sys.argv:sys.argv.remove("--legacy")
        from .desktop import main
    else:
        from .neural_app import main
    main()
