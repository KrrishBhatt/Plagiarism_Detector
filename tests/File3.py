# Binary search and stack implementation
def binary_search(sorted_list, target):
    low = 0
    high = len(sorted_list) - 1
    while low <= high:
        mid = (low + high) // 2
        if sorted_list[mid] == target:
            return mid
        elif sorted_list[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1

class Stack:
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        if not self.is_empty():
            return self.items.pop()
        return None

    def is_empty(self):
        return len(self.items) == 0

    def peek(self):
        if not self.is_empty():
            return self.items[-1]

def check_balanced(expression):
    stack = Stack()
    pairs = {')': '(', '}': '{', ']': '['}
    for ch in expression:
        if ch in '({[':
            stack.push(ch)
        elif ch in ')}]':
            if stack.is_empty() or stack.pop() != pairs[ch]:
                return False
    return stack.is_empty()

result = binary_search([1, 3, 5, 7, 9, 11], 7)
print(result)
print(check_balanced("{[()]}"))