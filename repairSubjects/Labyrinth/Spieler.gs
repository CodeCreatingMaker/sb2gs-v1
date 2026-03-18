set_x -123;
set_y -85;
set_size 8;
costumes "assets/7a9f5a11b847c9162c7983ad598bc364.svg" as "Fu\u00dfballer";
onflag {
    wait 1;
    until touching_mouse_pointer() {
        if color_is_touching_color("#fff31e", "#ffffff") {
            turn_left 90;
        }
        if color_is_touching_color("#ef2a2a", "#ab5644") {
            turn_right 90;
        }
    }
}
onflag {
    next_backdrop;
    pen_up;
    point_in_direction -90;
    goto -128, -155;
    erase_all;
    set_size 8;
    set_pen_size 10;
    set_pen_color "#61de2c";
    pen_down;
}
onflag {
    wait 1;
    until touching_mouse_pointer() {
        move 5;
    }
    pen_up;
    stop_all;
}
