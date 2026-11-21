"""Reject output aliases of source documents, artwork, and other outputs."""
from pathlib import Path
from .wire_format import require


def check_output_paths(inputs,outputs):
    protected=[Path(p).resolve() for p in inputs if p is not None]
    for output in outputs:
        output=Path(output)
        require(not output.is_dir(),'Output is a directory')
        resolved=output.resolve()
        for other in protected:
            require(resolved!=other and not (resolved.exists() and other.exists() and resolved.samefile(other)),
                    'Render inputs and outputs must use different files')
        protected.append(resolved)
