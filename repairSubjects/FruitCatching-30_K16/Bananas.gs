set_x -117;
set_y -38;
set_size 50;
point_in_direction 180;
set_rotation_style_left_right;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
onflag {
    set_size 50;
    point_in_direction 180;
    forever {
        change_y -8;
        if touching_mouse_pointer() {
            punkte += 8;
            goto random(-231, 231), 170;
        }
        if touching_color("#ff0000") {
            punkte += -8;
            say -8, 1;
            wait 1;
            goto random(-231, 231), 170;
        }
    }
}
