extends Node2D

# A 384 × 216 landscape drawn on a three-pixel grid.
var platforms := []
var rng := RandomNumberGenerator.new()

func box(x,y,w,h,color):
    draw_rect(Rect2(round(x)*3,round(y)*3,round(w)*3,round(h)*3),Color(color))

func pine(x,y,h,color):
    box(x-1,y-h,2,h,color)
    for i in range(4):
        var top = y-h+i*h*0.16
        var w = h*(0.10+0.026*i)
        for j in range(6):
            var half = round(w*(j+1)/6)
            box(x-half,top+j*h*0.052,2*half+1,ceil(h*0.053),color)

func ridge(base, height, color, trees):
    for x in range(0,386,2):
        var y = base+height*(sin(x*0.025-2)+0.34*sin(x*0.061)+0.10*sin(x*0.17))
        box(x,y,2,220-y,color)
        if trees and rng.randf()<0.32:
            pine(x,y+2,rng.randi_range(9,31),color)

func _draw():
    rng.seed = 462
    var colors = [Color("505895"),Color("ec8791"),Color("ffce93"),Color("ffe3ad")]
    for i in range(144):
        var t = i/48.0
        box(0,i,384,1,colors[int(t)].lerp(colors[int(t)+1],fmod(t,1.0)))
    for i in range(44):
        var x = rng.randi_range(0,384)
        var y = rng.randi_range(18,94)
        box(x,y,rng.randi_range(4,60),rng.randi_range(1,3),"ffdfab42")
    for r in [42,34,28]:
        draw_circle(Vector2(738,217),r*3,Color("ffdd9130"))
    for y in range(-23,24):
        var w = round(sqrt(552-y*y))
        box(246-w,72+y,2*w,1,"fff3c3")
    ridge(97,16,"bc7090",false)
    ridge(119,20,"815886",true)
    ridge(144,25,"483f70",true)
    for x in [10,36,55,106,292,329,365,379]:
        pine(x,172,rng.randi_range(58,116),"293859")
    for x in [4,25,355,380]:
        var h = rng.randi_range(107,153)
        pine(x,174,h,"182c49")
    box(0,168,384,48,"152038")
    for x in range(0,385,4):
        var y = 199+rng.randi_range(-4,4)+sin(x*0.04)*10
        box(x,y,5,225-y,"10192f")
    # Timber watch posts and a hanging trail marker.
    for x in [64,302]:
        box(x,123,4,45,"3a2843")
        box(x-2,125,17,3,"49324e")
        box(x+11,128,1,6,"422f4c")
        box(x+9,134,5,7,"ee8054")
        box(x+10,135,3,5,"ffed96")
        draw_circle(Vector2((x+11)*3,411),30,Color("ffa75d22"))
    for x in range(0,380,5):
        var y = 183 + 4*sin(x*0.075)
        box(x,y,rng.randi_range(1,5),1,"435e82")

    for p in platforms:
        ledge(p.x,p.y,p.z,p.w)

func ledge(cx, top, width, height):
    var start := int((cx-width/2)/3)
    var end := int((cx+width/2)/3)
    var y := int(top/3)
    box(start,y,end-start,height/3,"302640")
    for x in range(start,end,4):
        box(x,y,mini(4,end-x),rng.randi_range(5,10),"643954")
        if rng.randf()<0.5:
            box(x,y+10,3,3,"422d49")
        box(x,y,mini(4,end-x),rng.randi_range(2,5),"267170")
        if rng.randf()<0.5:
            box(x,y-rng.randi_range(1,3),1,3,"82cc8b")
    box(start,y,end-start,2,"98df8e")
    box(start,y,end-start,1,"d7f5a1")
