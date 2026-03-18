set_x -210;
set_y -89;
set_size 75;
point_in_direction 180;
costumes "assets/c5d67b3736b0d01ca526400cd233138d.svg" as "button2-a", "assets/a979c6305520615c22f33ea9a414f9eb.svg" as "button2-b";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop", "assets/01f5372ddac43001a2db4c82d71f37bb.wav" as "zoop";
onflag {
    set_drag_mode_not_draggable;
    set_x -210;
    forever {
        if key_pressed("up arrow") {
            change_y 15;
        }
        if key_pressed("down arrow") {
            change_y -15;
        }
    }
}
onflag {
    forever {
        if "Meine Punkte" > 1 {
            status = "Experte";
        }
        else {
            status = "Anf\u00e4nger";
        }
    }
}
