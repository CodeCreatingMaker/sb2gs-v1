set_x 36;
set_y 100;
set_size 90;
costumes "assets/9d9a58a8591b1a2c35e9d80a0969a6dc.svg" as "Kost\u00fcm1";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "Plopp";
onflag {
    forever {
        goto "Kopf";
        clone;
    }
}
onflag {
    wait punkte / 5;
    delete_this_clone;
}
