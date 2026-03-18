set_x 185;
set_y 135;
set_size 50;
point_in_direction 180;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
var zeit = 0;
var punkte = 0;
var time = 0;
var bunkte = 0;
onflag {
    forever {
        goto random(200, -200), 170;
        until touching_color("#ff0000") {
            move 7;
            point_in_direction 180;
            if touching_mouse_pointer() {
                punkte2 += 8;
                goto random(200, -200), 170;
            }
        }
    }
}
