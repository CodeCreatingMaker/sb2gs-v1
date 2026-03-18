set_x -119;
set_y -20;
set_size 50;
point_in_direction 180;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
onflag {
    show;
    set_size 50;
    goto random(-240, 240), 170;
    until zeit == 0 {
        move 10;
        change_x 0;
        if touching_color("#ff0000") {
            say "Hello!", 2;
            goto random(-240, 240), 170;
            punkte += -8;
            wait 1;
        }
        if touching_mouse_pointer() {
            punkte += 5;
            goto random(-240, 240), 170;
        }
    }
}
