import re

with open("unified.txt", "r") as f:
    text = f.read()

# Extract x[r,i] values

x = {}

# HiGHS prints 1 as 1.0000000000003 ----------> so match \S+ and round it, not a literal [01]
pattern = re.compile(r"^x_(\d+)_(\d+)\s+(\S+)\s*$", re.MULTILINE)

for match in pattern.finditer(text):

    r = int(match.group(1))
    i = int(match.group(2))
    value = round(float(match.group(3)))

    x[r, i] = value

# Active bytes per state

print("Active bytes per state:")

for r in range(12):

    active = sum(
        x.get((r, i), 0)
        for i in range(128)
    )

    print(f"State {r}: {active}")

# Active byte positions

# print("\nActive byte positions:")
# 
# for r in range(12):
# 
#     active_positions = []
# 
#     for i in range(128):
# 
#         if x.get((r, i), 0) == 1:
#             active_positions.append(i)
# 
#     print(f"State {r}:")
#     print(active_positions)

# State matrices

print("\nState matrices:")

for r in range(12):

    active = sum(
        x.get((r, i), 0)
        for i in range(128)
    )

    print(f"\nState {r} ({active} active bytes):")

    for i in range(8):

        row = []

        for j in range(16):

            byte_index = 8 * j + i

            row.append(
                x.get((r, byte_index), 0)
            )

        print(row)

# Active columns

print("\nActive columns:")

for r in range(12):

    active_columns = []

    for j in range(16):

        activity = sum(
            x.get((r, 8 * j + i), 0)
            for i in range(8)
        )

        if activity > 0:
            active_columns.append(j)

    print(f"State {r}: {active_columns}")

# Column activity

print("\nColumn activity:")

for r in range(12):

    activity = []

    for j in range(16):

        count = sum(
            x.get((r, 8 * j + i), 0)
            for i in range(8)
        )

        activity.append(count)

    print(f"State {r}: {activity}")

# Active bytes per state

counts = []

for r in range(12):

    active = sum(
        x.get((r, i), 0)
        for i in range(128)
    )

    counts.append(active)

print("\nActive bytes per state:")
print(" -> ".join(map(str, counts)))


### m4lwhere ###
