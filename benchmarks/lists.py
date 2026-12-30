import sys


def main(n):
    values = []
    for i in range(n):
        values.append(i ^ 0x1234)
    result = 0
    for value in values:
        result ^= value
    print(result)


if __name__ == "__main__":
    main(int(sys.argv[1]))
