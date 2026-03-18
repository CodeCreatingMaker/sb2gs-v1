set_y -100;
costumes "assets/d268260f51460466c77c12b94ed77669.svg" as "bananas";
sounds "assets/0b1e3033140d094563248e61de4039e5.wav" as "Chomp", "assets/0039635b1d6853face36581784558454.wav" as "Bite";
onflag {
    goto 0, -100;
    forever {
        if touching_mouse_pointer() {
            start_sound "Bite";
            punkte += 1;
            goto random(-230, 230), random(-170, 170);
        }
    }
}
