set_x 39;
set_y 100;
costumes "assets/b10f4d9991adc22596b54c4aa1ca3af5.svg" as "Kost\u00fcm1";
sounds "assets/e06e29398d770dae3cd57447439752ef.wav" as "Scream2", "assets/86dee6fa7cd73095ba17e4d666a27804.wav" as "Laugh3", "assets/db480f6d5ae6d494dbb76ffb9bd995d5.wav" as "Win";
onkey "up arrow" {
    point_in_direction 0;
}
onkey "right arrow" {
    point_in_direction 90;
}
onkey "down arrow" {
    point_in_direction 180;
}
onkey "left arrow" {
    point_in_direction -90;
}
onflag {
    punkte = 0;
    until punkte > 29 {}
    start_sound "Win";
    say "Gewonnen!", 1;
    stop_all;
}
onflag {
    goto 0, 100;
    point_in_direction 90;
    forever {
        move 3;
    }
}
onflag {
    until color_is_touching_color("#060000", "#00c782") {}
    start_sound "Scream2";
    say "Verloren!", 1;
    stop_all;
}
onflag {
    until touching_edge() {}
    start_sound "Laugh3";
    say "Verloren!", 1;
    stop_all;
}
