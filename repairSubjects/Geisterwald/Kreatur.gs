hide;
set_x 46;
set_y -81;
set_size 499;
costumes "assets/b7d9c3e452bdb93d76b5d0a6786e1d14.svg" as "blauer Geist", "assets/c88579c578f2d171de78612f2ff9c9d9.svg" as "wei\u00dfer Geist", "assets/4772a86a2c8f6bd3cc319337eb8dd974.svg" as "Fledermaus";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onclone {
    forever {
        hide;
        set_size random(50, 100);
        wait 1;
        goto_random_position;
        show;
        wait random(1, 3);
    }
}
onflag {
    hide;
    switch_costume "Fledermaus";
    repeat 3 {
        clone;
        next_costume;
    }
}
onclick {
    hide;
    start_sound "pop";
    punkte += 1;
}
