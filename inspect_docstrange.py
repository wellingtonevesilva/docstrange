from docstrange import DocumentExtractor
import os
from tempfile import NamedTemporaryFile


def inspect():
    try:
        extractor = DocumentExtractor()
        print("Extractor methods:", dir(extractor))

        # Create a dummy file to get a result object
        with NamedTemporaryFile(delete=False, suffix=".txt", mode="w") as f:
            f.write("test content")
            tmp_name = f.name

        try:
            result = extractor.extract(tmp_name)
            print("Result type:", type(result))
            print("Result methods:", dir(result))
        except Exception as e:
            print("Extraction failed during inspection:", e)
        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)

    except Exception as e:
        print("Inspection failed:", e)


if __name__ == "__main__":
    inspect()
