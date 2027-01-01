extends Node
## Deterministic playthrough using the same actions as the keyboard.
var world
var frame := 0
var failed := false
var first_count := 0
var started := Time.get_ticks_usec()
var started_memory := OS.get_static_memory_usage()

func check(condition, message):
    if not condition:
        push_error("Frame %d: %s" % [frame,message])
        failed = true

func _physics_process(_dt):
    frame += 1
    var flat = world.flat
    var solid = world.solid
    var flags = world.flags
    match frame:
        5: Input.action_press("right")
        21,76: Input.action_press("jump")
        22,77: Input.action_release("jump")
        63,116,237: Input.action_release("right")
        75: Input.action_press("right")
        140:
            check(flags.get("key",false) and not world.key.visible,"key pickup")
            check(flat.is_on_floor(),"land on key platform")
        145,290,300: Input.action_press("shift_world")
        146,291,301: Input.action_release("shift_world")
        156:
            check(flags.courtyard,"enter courtyard")
            Input.action_press("right")
        200:
            check(flags.courtyard,"before pit")
            world.switch_world()
            check(flags.courtyard,"no floor below")
        246: Input.action_press("forward")
        276: Input.action_release("forward")
        289:
            check(flags.get("open",false) and not flags.get("key",true),"unlock gate")
        296:
            check(not flags.courtyard and flags.taken and not world.key.visible,"no duplicate key")
        304:
            check(flags.courtyard and abs(solid.position.z+2.4)<0.05,"remember depth")
            check(solid.velocity.z==0,"no old forward momentum")
            var pos = solid.position
            check(not world.safe(solid,Vector3(-4.5,0.75,0),Vector3.ZERO,true),"inside wall")
            check(world.safe(solid,Vector3(0,4,0),Vector3(2,1,0),false),"clear jump")
            check(not world.safe(flat,Vector2(768,330),Vector2.ZERO,false),"fall into pit")
            check(solid.position==pos,"checks must not teleport")
            world.reset()
        310: Input.action_press("jump")
        311: Input.action_release("jump")
        318:
            var speed = flat.velocity
            world.switch_world()
            check(flags.courtyard and solid.velocity.y>0,"switch mid jump")
            check(abs(solid.velocity.y+speed.y/64.0)<0.001,"preserve jump")
        370:
            first_count = get_tree().get_node_count()
            var before_memory = OS.get_static_memory_usage()
            var before_time = Time.get_ticks_usec()
            for i in 100:
                var before = flags.courtyard
                world.switch_world()
                check(flags.courtyard!=before,"repeated transitions")
            check(get_tree().get_node_count()==first_count,"node leak")
            print("100 shifts | nodes=",first_count, " shifts_us=",Time.get_ticks_usec()-before_time,
                " shifts_bytes=",OS.get_static_memory_usage()-before_memory)
            print("Playthrough | memory_delta=",OS.get_static_memory_usage()-started_memory,
                " elapsed_us=",Time.get_ticks_usec()-started)
            if not failed: print("IKI_UFUK_OK")
            get_tree().quit(1 if failed else 0)
