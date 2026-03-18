hide;
costumes "assets/97930a5340a9b8020d785f5106def4e9.svg" as "apple";
sounds "assets/0b1e3033140d094563248e61de4039e5.wav" as "Chomp", "assets/a434069c58e79d42f5d21abb1c318919.wav" as "Goal Cheer";
onflag {
    forever {
        if touching_mouse_pointer() {
            start_sound "Goal Cheer";
            hide;
            punkte += 5;
            wait 2;
            show;
        }
    }
}
onflag {
    hide;
    wait 10;
    goto_random_position;
    show;
    forever {
        wait random(1, 7);
        goto random(-230, 230), random(-170, 170);
    }
}
