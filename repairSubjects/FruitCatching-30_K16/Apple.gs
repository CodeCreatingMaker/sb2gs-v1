set_x 113;
set_y -50;
set_size 50;
point_in_direction 180;
set_rotation_style_left_right;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    forever {
        change_y -5;
        if touching_mouse_pointer() {
            punkte += 5;
            goto random(-231, 231), 170;
        }
    }
}
onflag {
    zeit = 30;
    forever {
        wait 1;
        zeit += -1;
        if zeit == 0 {
            say "Ende!", 1;
            stop_all;
        }
        if touching_color("#ff0000") {
            say "Game Over!", 1;
            stop_all;
        }
    }
}
