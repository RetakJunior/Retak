import sys


def gcd(a, b):
    while b != 0:
        r = a % b
        a = b
        b = r
    return a


def main(n):
    total = 0
    for i in range(1, n):
        total += gcd(n, i)
    print(total)


if __name__ == "__main__":
    main(int(sys.argv[1]))
