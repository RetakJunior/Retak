extends Node2D

var wheel := Node2D.new()
var enemy := Area2D.new()
var lever := Area2D.new()
var platform := AnimatableBody2D.new()
var time := 0.0
var turning := false
var water := 470.0

func setup(world):
    name = "Mill"
    for body in [enemy,lever]:
        body.collision_layer = 0
        body.collision_mask = 2
        world.shape2(body,Vector2(44,46))
        add_child(body)
        body.body_entered.connect(func(other):
            if other==world.flat and visible: world.contact(body))
    enemy.name = "Guard"
    lever.name = "Lever"
    lever.position = Vector2(1035,477)
    wheel.position = Vector2(908,323)
    add_child(wheel)
    wheel.draw.connect(func():
        for radius in [102,82,28]:
            wheel.draw_circle(Vector2.ZERO,radius,Color("472842"),false,12)
            wheel.draw_circle(Vector2.ZERO,radius,Color("bd7447"),false,5)
        for i in 12:
            var direction = Vector2.from_angle(i*TAU/12)
            wheel.draw_line(direction*18,direction*107,Color("633342"),10)
            wheel.draw_line(direction*80,direction*110,Color("dd915c"),13)
        wheel.draw_circle(Vector2.ZERO,16,Color("ffd778")))
    platform.name = "Raft"
    platform.position = Vector2(627,425)
    world.shape2(platform,Vector2(104,20))
    add_child(platform)
    platform.draw.connect(func():
        platform.draw_rect(Rect2(-52,-10,104,20),Color("472842"))
        platform.draw_rect(Rect2(-52,-10,104,6),Color("69efe0"))
        for x in range(-45,46,15):
            platform.draw_rect(Rect2(x,-1,7,7),Color("dc9159")))
    enemy.draw.connect(func():
        enemy.draw_rect(Rect2(-21,-14,42,28),Color("231b38"))
        enemy.draw_rect(Rect2(-13,-19,26,38),Color("382349"))
        for x in [-11,4]: enemy.draw_rect(Rect2(x,-5,8,7),Color("ff7357"))
        enemy.draw_line(Vector2(-6,-12),Vector2(-22,-28),Color("654566"),6)
        enemy.draw_line(Vector2(6,-12),Vector2(22,-28),Color("654566"),6))
    lever.draw.connect(func():
        lever.draw_rect(Rect2(-22,13,44,12),Color("542b44"))
        var end = Vector2(17 if turning else -17,-19)
        lever.draw_line(Vector2(0,18),end,Color("fff0bb"),7)
        lever.draw_circle(end,10,Color("66f6c4" if turning else "ef6651")))

func active(enabled):
    visible = enabled
    platform.collision_layer = 1 if enabled else 0
    enemy.set_deferred("monitoring",enabled and not turning)
    lever.set_deferred("monitoring",enabled)
    set_physics_process(enabled)

func power(on):
    turning = on
    enemy.visible = not on
    enemy.set_deferred("monitoring",visible and not on)
    lever.queue_redraw()

func _physics_process(dt):
    time += dt
    platform.position.x = 767-129*cos(time*1.5)
    enemy.position = Vector2(445+105*sin(time*2.2),478+4*sin(time*6))
    if turning: wheel.rotation += dt*1.5
    water = move_toward(water,551 if turning else 470,dt*60)
    queue_redraw()

func _draw():
    draw_rect(Rect2(0,0,1152,648),Color("13235260"))
    draw_rect(Rect2(808,186,200,217),Color("533152"))
    for n in 10:
        draw_rect(Rect2(800+n*10,185-n*8,220-n*20,9),Color("392841"))
    for i in 10:
        draw_rect(Rect2(814+i*20,192,9,204),Color("834759"))
    for x in [835,948]:
        draw_rect(Rect2(x,204,32,46),Color("ffda87"))
    draw_rect(Rect2(704,water,128,648-water),Color("22698c"))
    for y in range(6):
        draw_line(Vector2(704,water+y*4), Vector2(832,water+y*4),Color("51c7c9"),2)
    for i in 16:
        var x = 710+fmod(time*72+i*23,108)
        var y = water+29+i*9
        draw_line(Vector2(x,y),Vector2(x+12,y),Color("7de2cc"),2)
