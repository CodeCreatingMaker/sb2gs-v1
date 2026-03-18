set_x 100;
set_y 100.00000000000003;
costumes "assets/551629f2a64c1f3703e57aaa133effa6.svg" as "star";
sounds "assets/32514c51e03db680e9c63857b840ae78.wav" as "collect";
onflag {
    set_pen_color "#ecd911";
    set_pen_size 3;
}
onflag {
    erase_all;
    pen_up;
    point_in_direction 90;
    goto 100, 100;
    pen_down;
    repeat 12 {
        forever {
            wait 0.1;
            move 50;
            turn_right 180;
            wait 0.1;
            turn_right 30;
            move 50;
        }
    }
    broadcast "SternGezeichnet";
    pen_up;
}
