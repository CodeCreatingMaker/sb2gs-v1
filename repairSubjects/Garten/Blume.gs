set_x 38;
set_y 117;
set_size 30;
point_in_direction 95;
costumes "assets/1f252d25f58897239cd0165bf7ed73ad.png" as "Blume";
onflag {
    switch_backdrop "Gras";
    point_in_direction 90;
    goto_random_position;
    forever {
        turn_right 5;
        wait 0.5;
        turn_left 5;
        wait 0.5;
    }
}
onflag {
    wait 2;
    forever {
        if touching_mouse_pointer() {
            punkte += 1;
            goto_random_position;
        }
    }
}
on "Kaktus ber\u00fchrt" {
    stop_other_scripts;
    think "Ohje!";
}
