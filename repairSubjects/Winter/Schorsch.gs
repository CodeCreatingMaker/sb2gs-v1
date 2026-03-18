set_x -70.00000000000001;
set_y -80;
set_size 20;
costumes "assets/083735cc9cd0e6d8c3dbab5ab9ee5407.svg" as "snowflake";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
on "SternGezeichnet" {
    goto -70, -80;
    point_in_direction 90;
    set_pen_size 1;
    set_pen_color "#92bbff";
    pen_down;
    repeat 12 {
        wait 0.1;
        move 30;
        turn_right 180;
        wait 0.1;
        move 30;
        turn_right 30;
    }
    pen_up;
}
