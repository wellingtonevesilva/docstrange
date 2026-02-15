from docstrange import DocumentExtractor
import os
import inspect
from tempfile import NamedTemporaryFile


def inspect_details():
    try:
        extractor = DocumentExtractor()

        with NamedTemporaryFile(delete=False, suffix=".txt", mode="w") as f:
            f.write("test content")
            tmp_name = f.name

        try:
            result = extractor.extract(tmp_name)
            print("--- Result Object ---")
            print("Type:", type(result))
            methods = [m for m in dir(result) if not m.startswith("__")]
            print("Methods/Attributes:", methods)

            if hasattr(result, "extract_data"):
                print(
                    "\nextract_data signature:", inspect.signature(result.extract_data)
                )
            else:
                print("\nextract_data NOT FOUND")

            if hasattr(result, "extract_csv"):
                print("\nextract_csv signature:", inspect.signature(result.extract_csv))
            else:
                print("\nextract_csv NOT FOUND")

        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)

    except Exception as e:
        print("Inspection failed:", e)


if __name__ == "__main__":
    inspect_details()
