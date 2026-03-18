set_x -221.336097539853;
set_y 128.48236190979495;
point_in_direction 135;
costumes "assets/406808d86aff20a15d592b308e166a32.svg" as "sun";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    goto -227, 130;
    point_in_direction 90;
    forever {
        move 2;
        turn_right 15;
        wait 1;
    }
}
