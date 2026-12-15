"""Configuración común de los tests. Sin datos reales de pacientes ni red."""

import os

# Backend no interactivo antes de que cualquier test importe pyplot: estos tests inspeccionan
# figuras y SVG, nunca los muestran. En Windows matplotlib elegiría Tk, cuyo intérprete acaba
# en mal estado al acumularse tests en la misma sesión («invalid command name tcl_findLibrary»).
# En Linux sin pantalla ya cae a Agg, por eso CI no lo ve. setdefault respeta un valor externo.
os.environ.setdefault("MPLBACKEND", "Agg")
