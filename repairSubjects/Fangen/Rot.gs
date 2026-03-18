set_x -226;
set_y 122;
set_size 80;
point_in_direction 118.36119432957372;
costumes "assets/22a94abfd8075dd10394b3e0299fc21f.svg" as "costume1";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop", "assets/46571f8ec0f2cc91666c80e312579082.wav" as "laser1";
onflag {
    hide;
    goto 0, 0;
    forever {
        until distance_to_mouse_pointer() > 250 {
            goto_random_position;
        }
        point_towards "Scheibe";
        clone;
        wait 2;
    }
}
on "losgleiten" {
    glide 0, 0, 3;
}
onflag {
    show;
    broadcast "losgleiten";
    until touching_mouse_pointer() {}
    move 5;
    if touching_color("#ff180b") {
        punktestand += 1;
        start_sound "pop";
    }
    else {
        leben += -1;
        start_sound "laser1";
    }
    delete_this_clone;
}
