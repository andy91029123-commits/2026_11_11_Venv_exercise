#匯入局部的module
from calculator import add, PI

print(add(3, 5))
print(PI)

print(subtract(60,25)) #這裡會報錯，因為subtract沒有被匯入