extends Node
## Retak 0.7 scene host. Subclass to build a scene or handle project events.
signal triggered(event: String)
var flags := {}
var elapsed := 0.0

func _ready():
    set_physics_process(false)
    if OS.has_feature("double"):
        push_error("Retak requires a single-precision Godot build")
        get_tree().quit(1)
        return
    var status := GDExtensionManager.load_extension("res://.retak/game.gdextension")
    if not status in [GDExtensionManager.LOAD_STATUS_OK, GDExtensionManager.LOAD_STATUS_ALREADY_LOADED]:
        push_error("Retak library could not be loaded")
        get_tree().quit(1)
        return
    set_physics_process(true)
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 0, 0)

func _physics_process(delta):
    elapsed += delta
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 1, delta)

func contact(other: Node):
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 2, other.get_instance_id())

func _lookup(id):
    var obj = instance_from_id(id) if is_instance_id_valid(id) else null
    if obj is Node and is_ancestor_of(obj) and not obj.is_queued_for_deletion():
        return obj
    return null

func rtk_node(path):
    var obj = get_node_or_null(path)
    if obj and _lookup(obj.get_instance_id()):
        return obj.get_instance_id()
    return null

func rtk_valid(id):
    return _lookup(id) != null

func rtk_named(id, label):
    var obj = _lookup(id)
    return obj.name == label if obj else null

func rtk_time():
    return elapsed

func rtk_down(action):
    return Input.is_action_pressed(action)

func rtk_pressed(action):
    return Input.is_action_just_pressed(action)

func rtk_axis(negative, positive):
    return Input.get_axis(negative, positive)

func rtk_flag(key):
    return flags.get(key, false)

func rtk_set_flag(key, value):
    flags[key] = value
    return true

func rtk_trigger(event):
    triggered.emit(event)
    return true

func rtk_camera(id):
    var obj = _lookup(id)
    if obj is Camera2D or obj is Camera3D:
        obj.make_current()
        return true
    return null

func rtk_grounded(id):
    var obj = _lookup(id)
    return obj.is_on_floor() if obj is CharacterBody2D or obj is CharacterBody3D else null

func rtk_position2(id):
    var obj = _lookup(id)
    return obj.position if obj is Node2D else null

func rtk_position3(id):
    var obj = _lookup(id)
    return obj.position if obj is Node3D else null

func rtk_velocity2(id):
    var obj = _lookup(id)
    return obj.velocity if obj is CharacterBody2D else null

func rtk_velocity3(id):
    var obj = _lookup(id)
    return obj.velocity if obj is CharacterBody3D else null

func rtk_place2(id, pos):
    var obj = _lookup(id)
    if obj is Node2D:
        obj.position = pos
        return true
    return null

func rtk_place3(id, pos):
    var obj = _lookup(id)
    if obj is Node3D:
        obj.position = pos
        return true
    return null

func rtk_move2(id, velocity):
    var obj = _lookup(id)
    if obj is CharacterBody2D:
        obj.velocity = velocity
        return obj.move_and_slide()
    return null

func rtk_move3(id, velocity):
    var obj = _lookup(id)
    if obj is CharacterBody3D:
        obj.velocity = velocity
        return obj.move_and_slide()
    return null
