costumes "assets/c5e73ab1fc107172a339690f648386cf.png" as "boardwalk";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
var punkte = -3;
var zeit = 26;
onflag {
    zeit = 30;
    forever {
        zeit += -1;
        wait 1;
    }
}
