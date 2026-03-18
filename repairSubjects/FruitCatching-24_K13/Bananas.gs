set_x 104;
set_y -142;
set_size 80;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
var zeit = 0;
var punkte = 0;
var time = 0;
var zeit2 = 0;
var bunkte = 0;
var deine_punkte = 0;
var timer_2 = 0;
onflag {
    forever {
        goto 104, 180;
        set_size 50;
        until touching_mouse_pointer() or touching_color("#ff0000") {
            change_y -7;
        }
        if touching_color("#ff0000") {
            say -8, 2;
        }
        if touching_mouse_pointer() {
            punkte2 += 8;
            say 8, 1;
        }
        goto 104, 180;
        goto random(-229, -156), 170;
    }
}
