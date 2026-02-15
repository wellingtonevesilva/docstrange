from docstrange import DocumentExtractor
import inspect


def inspect_init():
    try:
        print(f"Init signature: {inspect.signature(DocumentExtractor.__init__)}")
    except Exception as e:
        print(f"Error inspecting init: {e}")


if __name__ == "__main__":
    inspect_init()
