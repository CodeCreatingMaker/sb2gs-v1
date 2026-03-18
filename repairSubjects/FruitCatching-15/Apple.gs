set_x -144;
set_y 50;
set_size 50;
costumes "assets/6d0755b91a3ad976e2c6ca92c6e51b80.svg" as "apple";
sounds "assets/83a9787d4cb6f3b7632b4ddfebf74367.wav" as "pop";
var time = 0;
var zeit2 = 0;
var punkte2 = 0;
var bunkte = 0;
onflag {
    set_size 50;
    until zeit == 0 or false {
        goto random(-220, 220), 170;
        until zeit == 0 or touching_color("#ff0000") {
            change_y -5;
        }
    }
}
