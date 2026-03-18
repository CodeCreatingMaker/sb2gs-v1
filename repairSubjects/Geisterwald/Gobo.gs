hide;
set_x -110;
set_y 110;
set_size 60;
costumes "assets/f505a4e9eab5e40e2669a4462dba4c90.svg" as "gobo-a", "assets/5c0896569305ab177d87caa31aad2a72.svg" as "gobo-b", "assets/9d8021c216fb92cc708e1e96f3ed2b52.svg" as "gobo-c";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
onflag {
    punkte = 0;
    hide;
    goto -110, 110;
    wait 0.1;
    if punkte == 3 {
        show;
        say "Schon drei Punkte!", 2;
        hide;
    }
}
onflag {
    zeit = 10;
    wait 0.1;
    forever {
        wait 1;
        zeit += -1;
    }
}
onflag {
    wait 0.1;
    until zeit < 1 {}
    stop_all;
}
