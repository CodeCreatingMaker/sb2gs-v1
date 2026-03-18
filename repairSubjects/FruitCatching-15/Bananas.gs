set_x -162;
set_y -54;
set_size 50;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
onflag {
    set_size 50;
    until zeit == 0 {
        goto random(-220, 220), 170;
        until touching_color("#ff0000") or touching_mouse_pointer() {
            change_y -7;
        }
        if touching_color("#ff0000") {
            punkte += -8;
            say "-8 Punkte", 1;
        }
        if touching_mouse_pointer() {
            punkte += 8;
        }
        hide;
        wait 1;
        show;
    }
    punkte = 0;
}
