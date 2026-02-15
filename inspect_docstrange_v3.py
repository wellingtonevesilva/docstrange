from docstrange import DocumentExtractor
import inspect
import os
from tempfile import NamedTemporaryFile


def inspect_targeted():
    try:
        extractor = DocumentExtractor()
        with NamedTemporaryFile(delete=False, suffix=".txt", mode="w") as f:
            f.write("test content")
            tmp_name = f.name

        try:
            result = extractor.extract(tmp_name)

            print(f"Has extract_data: {hasattr(result, 'extract_data')}")
            if hasattr(result, "extract_data"):
                print(
                    f"extract_data signature: {inspect.signature(result.extract_data)}"
                )

            print(f"Has extract_csv: {hasattr(result, 'extract_csv')}")
            if hasattr(result, "extract_csv"):
                print(f"extract_csv signature: {inspect.signature(result.extract_csv)}")

            # Check for any other interesting methods
            all_methods = [m for m in dir(result) if not m.startswith("_")]
            print(f"All public methods: {all_methods}")

        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    inspect_targeted()
