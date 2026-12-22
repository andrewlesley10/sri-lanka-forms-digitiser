import argparse
import json

from digitiser.pipeline import run_pipeline
from digitiser.pipeline.cleanup import PhotoError, read_photo
from digitiser.pipeline.extract import OcrError


def main():
    parser = argparse.ArgumentParser(description="Read a character certificate request photo.")
    parser.add_argument("photo")
    args = parser.parse_args()
    try:
        result = run_pipeline(read_photo(args.photo))
    except (PhotoError, OcrError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
