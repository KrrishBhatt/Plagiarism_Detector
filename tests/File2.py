# Bubble Sort Implementation
def bubble_sort(numbers):
    length = len(numbers)
    for i in range(length):
        for j in range(0, length - i - 1):
            if numbers[j] > numbers[j + 1]:
                numbers[j], numbers[j + 1] = numbers[j + 1], numbers[j]
    return numbers

def compute_average(data):
    total = 0
    for value in data:
        total = total + value
    mean = total / len(data)
    return mean

def main():
    my_list = [64, 34, 25, 12, 22, 11, 90]
    result = bubble_sort(my_list)
    avg = compute_average(result)
    print(result)
    print(avg)

main()