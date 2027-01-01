@tool
extends AnimatableBody2D

@export_range(24,600,1) var width := 160.0:
    set(value):
        width = value
        resize()
@export_range(-800,800,1) var travel := 180.0:
    set(value):
        travel = value
        queue_redraw()
@export_range(0.25,30,0.05) var period := 4.0
@export var tint := Color("63dac4"):
    set(value):
        tint = value
        queue_redraw()
var elapsed := 0.0
var origin := Vector2.ZERO

func _ready():
    origin = position
    var hit := CollisionShape2D.new()
    hit.name = "Surface"
    hit.shape = RectangleShape2D.new()
    add_child(hit)
    resize()
    set_physics_process(not Engine.is_editor_hint())

func resize():
    if has_node("Surface"):
        $Surface.shape.size = Vector2(width,22)
    queue_redraw()

func _physics_process(dt):
    elapsed += dt
    position = origin + Vector2(travel*(1-cos(TAU*elapsed/period))/2,0)

func _draw():
    if Engine.is_editor_hint():
        draw_dashed_line(Vector2.ZERO,Vector2(travel,0),tint,2,8)
        draw_rect(Rect2(travel-width/2,-11,width,22),tint,false,2)
    draw_rect(Rect2(-width/2,-11,width,22),Color("242135"))
    draw_rect(Rect2(-width/2,-11,width,6),tint)
    for x in range(-int(width/2)+10,int(width/2)-3,18):
        draw_line(Vector2(x,-2),Vector2(x-6,7),tint.darkened(0.45),3)
