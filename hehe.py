from highspy import Highs, HighsVarType

##############################
#          model h           #
##############################
h = Highs()
##############################
#      model parameters      #
##############################
R_IN = 6
R_BW = 2
R_FW = 3
R = R_IN + R_BW + R_FW      # R = 2 + 6 + 3 = 11 --------> round dependent variables
STATES = R + 1              # there are total 12 states that we need to look at -----------> state variables
# x -> r => 0...11 for i => 0...127
# t -> r => 0...10 for j => 0...15
# c -> r => 0...10 for j => 0...15
ROWS = 8
COLS = 16
BYTES = 128

# the two ends of the path ----------> state 0 and state 10 (= R-1) --> refer drawing
STATE_OUT_BW = 0
STATE_OUT_FW = R - 1
STATE_FINAL  = R            # state 11 -> fully active (128/128) in the figure

# zero bytes wanted in the two end states
# C4 in the thesis says < 128 - 16, so only 17 zero bytes ----------> ref. pg. no.: 71
# but the output condition costs 2^(4 * zero bytes) and table 4.1 quotes 2^96
# => 24 zero bytes, which is what fig. 4.6 has ----------> 17 would give 2^68 < 2^72 (no distinguisher)
OUT_ZERO_BYTES = 24
OUT_MAX_ACTIVE = BYTES - OUT_ZERO_BYTES          # 104 ----------> for the end states
INNER_MAX_ACTIVE = BYTES - 17                    # 111 ----------> thesis value, kept for states 1 and 9
##############################
#    variables definitions   #
##############################
# x[r,i] => 12 states, 128 bytes => 12*128 = 1536 binary x variables
####
x = {}
for r in range(STATES):
    for i in range(BYTES):
        x[r, i] = h.addVariable(
            lb=0,
            ub=1,
            type=HighsVarType.kInteger,
            name=f"x_{r}_{i}"
        )

##############################
# t[r,j] => 12 rounds, 16 cols => = 12*16 = 192 binary t variables
####
t = {}
for r in range(STATES):
    for j in range(COLS):
        t[r, j] = h.addVariable(
            lb=0,
            ub=1,
            type=HighsVarType.kInteger,
            name=f"t_{r}_{j}"
        )
        
##############################
# c[r,j] => 12 rounds, 16 cols => 12*16 = 192 integer c variables
####
c = {}
for r in range(STATES):
    for j in range(COLS):
        c[r, j] = h.addVariable(
            lb=0,
            ub=8,
            type=HighsVarType.kInteger,
            name=f"c_{r}_{j}"
        )
        
##############################
## now we have in total 1536 + 192 + 192 variables
print("x variables:", len(x))
print("t variables:", len(t))
print("c variables:", len(c))

##############################
#        Constraints         #
##############################
# C1
# 16 * t[r,j] >= (sum_{i=0}^{7}(x[r, Sh(8j+i)] + sum_{i+0}^{7}(x[r+1, 8j+i])) (4.3 preliminary analysis - C1)
####

## Modeling ShiftByteWide(Sh)

# Sh(8j+i)
P_SHIFT = [0, 1, 2, 3, 4, 5, 6, 11] # ----------> ref. pg. no.: 67 (shift values for P)

def Sh_P(index):     # Sh(8j+i) ----> byte currently at 8j+i, apply appropriate Sh mapping, and determine which byte position it maps to
# ----------------------------------> that is the value of i.
    row = index % 8  # -------------> row = i
    col = index // 8 # -------------> col = j

    shifted_col = (col + P_SHIFT[row]) % 16

    # Sh(8j+i) = 8 * ((j + P_SHIFT[row])(mod c)) + i
    return 8 * shifted_col + row

## verification that Sh_P works
# for j in range(2):
#     for i in range(8):
#         index = 8 * j + i
#         print(
#             f"index={index}, "
#             f"row={i}, "
#             f"col={j}, "
#             f"shifted={Sh_P(index)}"
#         )

c1_count = 0

for r in range(R):                           # -----------> r = 11 or 12? 11 is right
    for j in range(COLS):

        # First sum:
        # sum_{i=0}^{7} x[r, Sh(8j+i)]
        shifted_activity = 0

        for i in range(ROWS):
            index = 8 * j + i
            shifted_index = Sh_P(index)

            shifted_activity += x[r, shifted_index]

        # Second sum:
        # sum_{i=0}^{7} x[r+1, 8j+i]       we have r+1 so if we take r = 12 then we go out of bounds
        next_activity = 0              # - constraint still remains true as it still satisfies the MDS condition
        
        for i in range(ROWS):
            index = 8 * j + i

            next_activity += x[r + 1, index]

        # Total activity appearing in C1
        activity = shifted_activity + next_activity

        # 9 * t[r,j] <= activity
        h.addConstr(
            activity >= 9 * t[r, j],
            name=f"C1_lower_{r}_{j}"
        )
        c1_count += 1

        # activity <= 16 * t[r,j]
        h.addConstr(
            activity <= 16 * t[r, j],
            name=f"C1_upper_{r}_{j}"
        )
        c1_count += 1

print("C1 constraints:", c1_count)

##############################
# C2
# sum_{j=0}^{15}(t[r,j] <= 7) for inbound states --> state 2 to state 8 --> refer drawing
# the thesis sums over r and not j ----------> that way it says nothing (7 binary terms <= 7)
# the prose says "at most 7 active columns per round" ----------> that is the one we want
####

c2_count = 0

for r in range(R_BW, R_BW + R_IN + 1):          # for each state in inbound phase
    h.addConstr(
        sum(t[r, j] for j in range(COLS)) <= 7, # max 7 cols can be active
        name=f"C2_7_{r}"
    )
    # this lower bound is not in the thesis ----------> but without it the all-zero path
    # is feasible and gives objective 0, which beats 138, so keep it
    h.addConstr(
        sum(t[r, j] for j in range(COLS)) >= 3, # at least 3 cols active
        name=f"C2_3_{r}"
    )
    c2_count += 1

    
print("C2 constraints:", c2_count)

##############################
# C3
# sum_{i=0}^{127}(x[r,i] <= 127) --> for first 11 states   r = 0..10
# the last sate according to the figure has 128/128 bytes active so it does not hold for the final state
####

c3_count = 0

for r in range(R):

    activity = 0

    for i in range(BYTES):
        activity += x[r, i]

    h.addConstr(
        activity <= 127,
        name = f"C3_127_{r}"
    )
    # h.addConstr(
    #     activity >= 25,
    #     name = f"C3_25_{r}"
    # )
    c3_count += 1

print("C3 constraints:", c3_count)

##############################
# C4
# sum_{i=0}^{127}(x[rout,i] <= 111) 
# rout here seems to be states 0, 1, 9, 10
####

c4_count = 0

# the end states carry the output condition ----------> so they get 24 zero bytes
# and not the thesis' 17; both ends of the fig. 4.6 path sit at exactly 104
for r in (STATE_OUT_BW, STATE_OUT_FW):          # states 0 and 10

    activity = sum(x[r, i] for i in range(BYTES))

    h.addConstr(
        activity <= OUT_MAX_ACTIVE,             # <= 104  <=>  >= 24 zero bytes
        name=f"C4_out_{r}"
    )
    c4_count += 1

# inner outbound states keep the thesis value ----------> rout is not really defined there
# not binding anyway, the fig. 4.6 path has 53 here
for r in (STATE_OUT_BW + 1, STATE_OUT_FW - 1):  # states 1 and 9

    activity = sum(x[r, i] for i in range(BYTES))

    h.addConstr(
        activity <= INNER_MAX_ACTIVE,           # <= 111
        name=f"C4_inner_{r}"
    )
    c4_count += 1

print("C4 constraints:", c4_count)

##############################
# C5
####

c5_count = 0

for r in range(R):
    for j in range(COLS):

        if r >= R_BW:
            # Forward / inbound side                      ---> look forward irrespective of it being in inbound phase or forward phase
            # c[r,j] = 8 - sum_{i=0}^{7}(x[r+1, 8j+i])    ---> what is forward? state after MB that is [r+1, 8j+i] for all j and r greater than R_BW

            h.addConstr(
                c[r, j] == 8 - sum(x[r + 1, 8 * j + i] for i in range(ROWS)),
                name=f"C5_forward_{r}_{j}"
            )

        else:
            # Backward side                               ---> look backward for backward phase
            # c[r,j] = 8 - sum_{i=0}^{7}(x[r, Sh(8j+i)])  ---> what is backward? state before MB that is [r, Sh(8j+i)] for all j and r smaller than R_BW

            h.addConstr(
                c[r, j] == 8 - sum(x[r, Sh_P(8 * j + i)] for i in range(ROWS)),
                name=f"C5_backward_{r}_{j}"
            )

        c5_count += 1

print("C5 constraints:", c5_count)

##############################
# C6
# sum_{i=0}^{127}(x[r(u), i]) = sum_{i=0}^{127}(x[r(v), i]) for all inbound states where r(u) != r(v)
##############################

c6_count = 0

# Reference = first inbound state
reference_activity = sum(x[2, i] for i in range(BYTES))

# Compare every other inbound state with the reference
for r in range(3, 9):

    activity = sum(x[r, i] for i in range(BYTES))

    h.addConstr(
        activity == reference_activity,
        name=f"C6_{r}"
    )

    c6_count += 1

print("C6 constraints:", c6_count)

##############################
# C7
# x[11,i] = 1 for all i --> final state is fully active 128/128 --> refer drawing  ----------> not in the thesis
# that is why C3 skips state 11, so write it down instead of only assuming it
# C1 on the last transition then forces activity in every column of state 10 and so on backwards
####

c7_count = 0

for i in range(BYTES):
    h.addConstr(
        x[STATE_FINAL, i] == 1,
        name=f"C7_final_{i}"
    )
    c7_count += 1

print("C7 constraints:", c7_count)

##############################
# Objective Function
## min sum_{r=0}^{R}(sum_{j=0}^{15}(c[r,j] - 8(1 - t[r,j]))) ref. pg. no.: 71 (4.3 preliminary analysis - objective function)

## objective terms => for 11 rounds and 16 cols => 11*16 = 176 objective terms
##############################
## commented out for now
objective = 0 # init

for r in range(R):
    for j in range(COLS):
        objective += c[r, j] - 8 * (1 - t[r, j])

# h.addConstr(
#     objective >= -50,
#     name="DEBUG_not_minus_128"
# )

##############################
# Writing the model
##############################

h.setObjective(objective)
h.setMinimize()

h.writeModel("unified.lp")

##############################
### m4lwhere ###
