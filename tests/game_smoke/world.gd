extends "res://.retak/host.gd"

func _ready():
    for b in [CharacterBody2D.new(), StaticBody2D.new()]:
        var c := CollisionShape2D.new()
        c.shape = RectangleShape2D.new()
        b.add_child(c)
        b.name = "Player" if b is CharacterBody2D else "Wall"
        b.position.x = 0 if b is CharacterBody2D else 60
        add_child(b)
    triggered.connect(func(s):
        if s == "hit":
            var collision = $Player.get_slide_collision(0)
            contact.call_deferred(collision.get_collider())
        if s == "done": get_tree().quit())
    Input.action_press("ui_right")
    super()
