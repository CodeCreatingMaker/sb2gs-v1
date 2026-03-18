set_x 207;
set_y 45.56;
set_size 75;
point_in_direction 180;
costumes "assets/c5d67b3736b0d01ca526400cd233138d.svg" as "button2-a", "assets/a979c6305520615c22f33ea9a414f9eb.svg" as "button2-b";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop", "assets/01f5372ddac43001a2db4c82d71f37bb.wav" as "zoop";
onflag {
    goto 207, 0;
    set_drag_mode_not_draggable;
    forever {
        glide 207, 136, 1;
        glide 207, -136, 1;
    }
}
