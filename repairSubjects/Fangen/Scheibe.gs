set_size 50;
point_in_direction -57;
costumes "assets/31d62d2cdf39be850f2d2223cc46229a.svg" as "Unbenannt";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    forever {
        if key_pressed("right arrow") {
            turn_right 3;
        }
        if key_pressed("left arrow") {
            turn_left 3;
        }
    }
}
onflag {
    goto 0, 0;
    point_in_direction 90;
    set_drag_mode_not_draggable;
}
onflag {
    leben = 3;
    punktestand = 0;
    until leben < 1 {}
    stop_all;
}
