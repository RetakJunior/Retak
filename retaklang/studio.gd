@tool
extends EditorPlugin

const Platform = preload("platform.gd")
var panel: VBoxContainer
var output: RichTextLabel
var info: Label

func _enter_tree():
    panel = VBoxContainer.new()
    panel.name = "Retak"
    panel.custom_minimum_size.x = 228
    panel.add_theme_constant_override("separation",8)
    add_control_to_dock(DOCK_SLOT_LEFT_BR,panel)
    var title := Label.new()
    title.text = "  RETAK    /    0.8"
    title.add_theme_font_size_override("font_size",19)
    title.add_theme_color_override("font_color",Color("ff945d"))
    panel.add_child(title)
    info = Label.new()
    info.text = "  main.rtk"
    panel.add_child(info)
    button("Denetle","Script",compile_game.bind(false))
    button("Oyunu çalıştır","Play",EditorInterface.play_main_scene)
    button("Durdur","Stop",EditorInterface.stop_playing_scene)
    panel.add_child(HSeparator.new())
    button("Hareketli platform","AnimatableBody2D",add_platform)
    button("Dosya içe aktar","Folder",choose_files)
    output = RichTextLabel.new()
    output.size_flags_vertical = Control.SIZE_EXPAND_FILL
    output.custom_minimum_size.y = 96
    output.selection_enabled = true
    output.text = "Bir nesne seçerek özelliklerini sağdaki panelde düzenle."
    panel.add_child(output)
    show_panel.call_deferred()
    if OS.get_environment("RETAK_STUDIO_TEST") == "1":
        verify.call_deferred()

func show_panel():
    for i in 200:
        await get_tree().process_frame
        if EditorInterface.get_edited_scene_root(): break
    if EditorInterface.get_edited_scene_root() is Node2D:
        EditorInterface.set_main_screen_editor("2D")
    var tabs = panel.get_parent()
    if tabs is TabContainer: tabs.current_tab = tabs.get_tab_idx_from_control(panel)

func _exit_tree():
    remove_control_from_docks(panel)
    panel.queue_free()

func button(title,icon_name,action):
    var control := Button.new()
    control.text = title
    control.alignment = HORIZONTAL_ALIGNMENT_LEFT
    control.icon = panel.get_theme_icon(icon_name,"EditorIcons")
    control.pressed.connect(action)
    panel.add_child(control)

func compile_game(build):
    var python = OS.get_environment("RETAK_PYTHON")
    var entry = OS.get_environment("RETAK_ENTRY")
    var args := PackedStringArray(["game","build"] if build else ["check"])
    args.append(ProjectSettings.globalize_path("res://main.rtk"))
    if not entry.is_empty(): args.insert(0,entry)
    var lines := []
    var status = OS.execute(python if not entry.is_empty() else "retak",args,lines,true)
    info.text = "  main.rtk   •   " + ("Hazır" if status==0 else "Hata")
    info.modulate = Color("83e6ce" if status==0 else "ff948b")
    output.text = "\n".join(lines)
    return status == 0

func _build():
    return compile_game(true)

func add_platform():
    var root = EditorInterface.get_edited_scene_root()
    if not root:
        output.text = "Önce bir sahne aç."
        return
    var platform = Platform.new()
    platform.name = "Platform"
    platform.position = Vector2(340,360)
    var history = get_undo_redo()
    history.create_action("Retak platformu ekle",UndoRedo.MERGE_DISABLE,root)
    history.add_do_method(root,"add_child",platform,true)
    history.add_do_method(platform,"set_owner",root)
    history.add_do_reference(platform)
    history.add_undo_method(root,"remove_child",platform)
    history.commit_action()
    EditorInterface.get_selection().clear()
    EditorInterface.get_selection().add_node(platform)
    EditorInterface.inspect_object(platform)
    output.text = "Platformu sürükle. Width genişliği, Travel mesafeyi, Period tur süresini ayarlar."

func choose_files():
    var dialog = EditorFileDialog.new()
    dialog.access = EditorFileDialog.ACCESS_FILESYSTEM
    dialog.file_mode = EditorFileDialog.FILE_MODE_OPEN_FILES
    dialog.add_filter("*.png,*.jpg,*.webp,*.glb,*.wav,*.ogg,*.mp3","Oyun dosyaları")
    panel.add_child(dialog)
    dialog.files_selected.connect(import_assets)
    dialog.visibility_changed.connect(func():
        if not dialog.visible: dialog.queue_free())
    dialog.popup_centered_ratio(0.65)

func import_assets(paths):
    var dir = ProjectSettings.globalize_path("res://assets")
    DirAccess.make_dir_recursive_absolute(dir)
    output.clear()
    for path in paths:
        var dest = dir.path_join(path.get_file())
        if FileAccess.file_exists(dest):
            output.add_text("Korundu • "+path.get_file()+"\n")
        elif DirAccess.copy_absolute(path,dest)==OK:
            output.add_text("Eklendi • "+path.get_file()+"\n")
        else:
            output.add_text("Kopyalanamadı • "+path.get_file()+"\n")
    EditorInterface.get_resource_filesystem().scan()

func verify():
    for i in 300:
        await get_tree().process_frame
        if EditorInterface.get_edited_scene_root(): break
    var root = EditorInterface.get_edited_scene_root()
    if not root or not compile_game(true):
        push_error("Retak Studio test setup failed")
        get_tree().quit(1)
        return
    var count = root.get_child_count()
    add_platform()
    var history = get_undo_redo()
    var stack = history.get_history_undo_redo(history.get_object_history_id(root))
    var ok = root.get_child_count()==count+1
    stack.undo()
    ok = ok and root.get_child_count()==count
    stack.redo()
    ok = ok and root.get_child_count()==count+1
    stack.undo()
    if ok: print("STUDIO_OK")
    get_tree().quit(0 if ok else 1)
