"""Alder Creek Equities — sandbox entry point.

The make.fun sandbox runs this file with no network and no secrets.
Its only job is to publish the predicted.gg bind proof that was
created before submission: copy PREDICTED.json, byte for byte, to
/output/PREDICTED.json so the grader can verify the agent handle,
the resting bind order, and its signed receipt.

Source lookup: PREDICTED.json next to main.py, else /bot/.
The copy is deliberately dumb: no parsing or reformatting.
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = (
    os.path.join(HERE, "PREDICTED.json"),
    "/bot/PREDICTED.json",
)
DEFAULT_OUTPUT_DIR = "/output"
OUTPUT_NAME = "PREDICTED.json"


def find_source(candidates=CANDIDATES):
    """Return the first existing PREDICTED.json path, or None."""
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def publish(source, output_dir):
    """Copy *source* into *output_dir* byte-identically.

    Creates the output directory when it does not exist yet and
    returns the destination path.
    """
    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, OUTPUT_NAME)
    # copyfile copies bytes only (no metadata), which keeps the
    # published proof identical to the committed proof.
    shutil.copyfile(source, destination)
    return destination


def main(argv=None):
    """Entry point. Optional argv[1] overrides the output directory.

    The override exists for local testing; the sandbox runs with
    no arguments and gets the default /output directory.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    output_dir = argv[0] if argv else DEFAULT_OUTPUT_DIR
    source = find_source()
    if source is None:
        print("PREDICTED.json not found next to main.py or in /bot",
              file=sys.stderr)
        return 1
    destination = publish(source, output_dir)
    size = os.path.getsize(destination)
    # Sanity: a truncated copy must fail loudly, never silently.
    if size != os.path.getsize(source):
        print("copy size mismatch", file=sys.stderr)
        return 1
    print(f"published {destination} ({size} bytes) from {source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
