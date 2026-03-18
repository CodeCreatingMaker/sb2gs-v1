set_x 146;
set_y -10;
set_size 50;
point_in_direction 180;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    forever {
        goto random(200, -200), 170;
        until touching_color("#ff0000") {
            move 5;
            point_in_direction 180;
            if touching_mouse_pointer() {
                punkte2 += 5;
                goto random(200, -200), 170;
            }
        }
    }
}
