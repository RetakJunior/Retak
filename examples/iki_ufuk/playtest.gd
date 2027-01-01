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
    if "--verify-checkpoint" in OS.get_cmdline_user_args():
        if frame == 2: Input.action_press("load")
        if frame == 4:
            check(flags.get("power",false) and flags.get("open",false) and flags.get("taken",false),"disk restore")
            check(not world.key.visible and world.mill.turning and world.mill.visible,"world restore")
            if not failed: print("RELOAD_OK")
            get_tree().quit(1 if failed else 0)
        return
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
            Input.action_press("restore")
        371: Input.action_release("restore")
        375:
            check(flags.get("open",false) and not world.key.visible,"gate checkpoint")
            Input.action_press("enter_mill")
        376: Input.action_release("enter_mill")
        380:
            check(world.mill.visible and not flags.courtyard,"mill entry")
            check(not world.rtk_save_game("../bad"),"slot validation")
            flat.position = world.mill.enemy.position+Vector2(0,22)
        385:
            check(flat.position.x<150,"guard respawn")
            world.switch_world()
        390:
            check(flags.courtyard,"mill shift out")
            Input.action_press("back")
        410:
            Input.action_release("back")
            Input.action_press("right")
        575:
            Input.action_release("right")
            check(abs(solid.position.x-6.2)<0.3,"cross courtyard")
            world.switch_world()
        580: Input.action_press("right")
        593:
            Input.action_release("right")
            check(flags.get("power",false) and world.mill.turning,"wheel activated")
            check(not world.mill.enemy.visible,"guard defeated")
            Input.action_press("save")
        594: Input.action_release("save")
        600:
            check(world.rtk_save_game("journey"),"rotate save")
            var broken = FileAccess.open(world.save_path("journey"),FileAccess.WRITE)
            broken.store_string("{")
            broken.close()
            world.reset()
            Input.action_press("load")
        601: Input.action_release("load")
        608:
            check(flags.get("power",false) and world.mill.turning,"recover backup")
            check(world.rtk_save_game("journey"),"replace corrupt primary")
            for speaker in world.get_node("FX").get_children():
                if speaker is AudioStreamPlayer: speaker.stop()
        640:
            if not failed: print("IKI_UFUK_OK")
            get_tree().quit(1 if failed else 0)
