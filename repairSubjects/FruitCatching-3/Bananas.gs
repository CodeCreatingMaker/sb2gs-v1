set_x -217;
set_y -183;
set_size 50;
costumes "assets/26140bfe580ae9bfa93b43dba49005e1.svg" as "bananas";
onflag {
    if touching_mouse_pointer() {
        punkte += 8;
        if touching_color("#ff0000") {
            say -8;
        }
        set_size 50;
        forever {
            change_y -7;
        }
    }
}
onkey "right arrow" {
    goto random(-240, 240), -183;
}
onflag {
    forever {
        goto random(-240, 240), 19;
        forever {
            change_y -5;
            if touching_mouse_pointer() {
                punkte += 1;
                goto random(-240, 240), 170;
            }
            if touching_color("#ff0000") {
                punkte += 8;
                say -8, 2;
            }
        }
    }
}
onkey "space" {
    repeat 30 {
        zeit += 1;
    }
}
onkey "right arrow" {
    goto random(1, 10), -180;
}
