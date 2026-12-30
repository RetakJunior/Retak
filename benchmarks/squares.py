import sys


def main(n):
    total = 0
    for i in range(n):
        x = i & 65535
        total += x * x
    print(total)


if __name__ == "__main__":
    main(int(sys.argv[1]))
