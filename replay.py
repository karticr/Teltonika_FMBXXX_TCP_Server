from avlDecoder import avlDecoder

if __name__ == "__main__":
    avl = avlDecoder()

    with open("raw.txt", "r") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()

            # Skip empty lines
            if not line:
                continue

            try:
                res = avl.decodeAVL(line)
                print(f"Line {line_no}:")
                print(res)

            except ValueError as e:
                print(f"Line {line_no}: invalid hex data ({e})")
            except Exception as e:
                print(f"Line {line_no}: decode error ({e})")
