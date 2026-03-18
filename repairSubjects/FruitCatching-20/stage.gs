costumes "assets/c5e73ab1fc107172a339690f648386cf.png" as "boardwalk";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
var punkte2 = 930;
var zeit2 = 32;
onflag {
    punkte2 = 0;
}
onflag {
    zeit2 = 30;
    forever {
        wait 1;
        zeit2 += -1;
    }
}
