// SCD - AYANOKOJI vs L (CANON) - monta a edit inteira no After Effects.
// Uso: Arquivo > Scripts > Executar arquivo de script, e escolha a pasta com as imagens.
// Imagem que faltar vira um fundo colorido com o nome dela, para trocar depois.
(function () {
    // ===== PODE MEXER AQUI =====
    var FONTE = "Arial-BoldMT";           // nome PostScript da fonte
    var NOME_A = "KIYOTAKA AYANOKOJI";
    var NOME_L = "L LAWLIET";
    var VERSAO_L = "CANON";
    var DIFF = "MID DIFF (+)";
    var COR_A = [0.90, 0.13, 0.22];
    var COR_L = [0.45, 0.76, 1.00];
    var FORCA_SHAKE = 1.0;                // 0.7 = mais leve, 1.2 = mais forte
    // [categoria, vencedor, forca do shake no resultado]
    var ROUNDS = [
        ["FULL-SCALE IQ", "A", 1.00],
        ["EMOTIONAL INTELLIGENCE", "A", 0.75],
        ["SOCIAL INTELLIGENCE", "A", 0.85],
        ["ADVERSITY CAPACITY", "A", 0.95],
        ["MANIPULATION", "A", 1.00],
        ["DECEPTION", "A", 0.80],
        ["THINKING", "A", 0.70],
        ["REASONING", "L", 1.15],
        ["PLANNING", "A", 1.00],
        ["STRATEGY", "A", 0.85],
        ["DEDUCTION", "L", 1.15],
        ["PSYCHOLOGY", "A", 0.90],
        ["FORESIGHT", "A", 0.75],
        ["SENSORY", "A", 0.70],
        ["ADAPTABILITY", "A", 0.90],
        ["OVERALL", "A", 1.20]
    ];
    // ===== TEMPO (medido na musica) =====
    var DROP = 4.001, BATIDA = 0.80801, FIM = 31.4;
    var W = 1080, H = 1350, FPS = 60, ZOOM = 118;

    var pasta = Folder.selectDialog("Escolha a pasta com as imagens e a musica");
    if (!pasta) { return; }
    app.beginUndoGroup("Montar SCD");
    var arquivos = pasta.getFiles();
    var usados = {}, faltando = [];
    var dirSegs = app.project.items.addFolder("SCD_segmentos");
    var dirMidia = app.project.items.addFolder("SCD_midia");

    function noFrame(t) { return Math.round(t * FPS) / FPS; }

    function achar(nome) {
        if (usados[nome] !== undefined) { return usados[nome]; }
        var item = null, i, base;
        for (i = 0; i < arquivos.length; i++) {
            if (!(arquivos[i] instanceof File)) { continue; }
            base = decodeURI(arquivos[i].name).toLowerCase().replace(/\.[^.]*$/, "");
            if (base === nome) {
                try {
                    item = app.project.importFile(new ImportOptions(arquivos[i]));
                    item.parentFolder = dirMidia;
                } catch (e) { item = null; }
                break;
            }
        }
        if (!item) { faltando.push(nome); }
        usados[nome] = item;
        return item;
    }

    function novaComp(nome, w, h, dur) {
        var c = app.project.items.addComp(nome, w, h, 1, dur, FPS);
        c.parentFolder = dirSegs;
        return c;
    }

    function tr(layer, prop) { return layer.property("ADBE Transform Group").property(prop); }

    function texto(comp, str, x, y, tam, cor, track) {
        var l = comp.layers.addText(str);
        var p = l.property("ADBE Text Properties").property("ADBE Text Document");
        var d = p.value;
        d.resetCharStyle();
        d.font = FONTE;
        d.fontSize = tam;
        d.applyFill = true;
        d.fillColor = cor;
        d.applyStroke = false;
        d.tracking = track;
        d.justification = ParagraphJustification.CENTER_JUSTIFY;
        p.setValue(d);
        tr(l, "ADBE Position").setValue([x, y]);
        try {
            var s = l.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
            s.property("ADBE Drop Shadow-0002").setValue(230);
            s.property("ADBE Drop Shadow-0004").setValue(0);
            s.property("ADBE Drop Shadow-0005").setValue(28);
        } catch (e) {}
        return l;
    }

    // coloca a midia cobrindo a comp inteira
    function fundo(comp, nome, cor) {
        var it = achar(nome), l, k;
        if (it) {
            l = comp.layers.add(it);
            k = 100 * Math.max(comp.width / it.width, comp.height / it.height);
            tr(l, "ADBE Scale").setValue([k, k]);
            if (it.hasAudio) { l.audioEnabled = false; }
        } else {
            l = comp.layers.addSolid([cor[0] * 0.28, cor[1] * 0.28, cor[2] * 0.28], "TROCAR_" + nome, comp.width, comp.height, 1);
            texto(comp, nome, comp.width / 2, comp.height * 0.3, 40, cor, 0);
        }
        return l;
    }

    function vinheta(comp) {
        var v = comp.layers.addSolid([0, 0, 0], "vinheta", W, H, 1);
        var m = v.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
        var s = new Shape(), cx = W / 2, cy = H / 2, rx = W * 0.62, ry = H * 0.60, q = 0.5523;
        s.vertices = [[cx, cy - ry], [cx + rx, cy], [cx, cy + ry], [cx - rx, cy]];
        s.inTangents = [[-rx * q, 0], [0, -ry * q], [rx * q, 0], [0, ry * q]];
        s.outTangents = [[rx * q, 0], [0, ry * q], [-rx * q, 0], [0, -ry * q]];
        s.closed = true;
        m.property("ADBE Mask Shape").setValue(s);
        m.inverted = true;
        m.property("ADBE Mask Feather").setValue([380, 380]);
        tr(v, "ADBE Opacity").setValue(75);
    }

    var metades = {};
    function metade(nome, cor) {
        if (!metades[nome]) {
            metades[nome] = novaComp("METADE_" + nome, W, H / 2, 6);
            fundo(metades[nome], nome, cor);
        }
        return metades[nome];
    }

    function dividido(comp, a, l) {
        var x = comp.layers.add(metade(a, COR_A));
        tr(x, "ADBE Position").setValue([W / 2, H / 4]);
        x = comp.layers.add(metade(l, COR_L));
        tr(x, "ADBE Position").setValue([W / 2, H * 3 / 4]);
        vinheta(comp);
        x = comp.layers.addSolid([0, 0, 0], "faixa", W, 74, 1);
        tr(x, "ADBE Opacity").setValue(82);
        x = comp.layers.addSolid([1, 1, 1], "linha_cima", W, 3, 1);
        tr(x, "ADBE Position").setValue([W / 2, H / 2 - 38]);
        x = comp.layers.addSolid([1, 1, 1], "linha_baixo", W, 3, 1);
        tr(x, "ADBE Position").setValue([W / 2, H / 2 + 38]);
    }

    var main = app.project.items.addComp("SCD_AYANOKOJI_vs_L", W, H, 1, FIM, FPS);
    main.motionBlur = true;
    main.shutterAngle = 300;

    function chaves(prop, lista) {
        for (var i = 0; i < lista.length; i++) { prop.setValueAtTime(lista[i][0], lista[i][1]); }
    }

    function luz(cor, nome, t, modo, lista) {
        var s = main.layers.addSolid(cor, nome, W, H, 1);
        s.blendingMode = modo;
        s.inPoint = t;
        s.outPoint = Math.min(FIM, lista[lista.length - 1][0]);
        chaves(tr(s, "ADBE Opacity"), lista);
        return s;
    }

    // DECAI: tamanho do tranco a cada 2 quadros. Alterna horizontal e diagonal.
    var DECAI = [1, -0.78, 0.55, -0.36, 0.2, -0.1, 0.04, 0];
    function segmento(comp, t0, t1, forca, n, saida) {
        var l = main.layers.add(comp), i, k, lado, a, pos = [], rot = [];
        t0 = noFrame(t0); t1 = noFrame(t1);
        l.startTime = t0; l.inPoint = t0; l.outPoint = t1;
        l.motionBlur = true;
        a = 72 * forca * FORCA_SHAKE;
        lado = (n % 2 === 0) ? 1 : -1;
        for (i = 0; i < DECAI.length; i++) {
            k = DECAI[i] * a * lado;
            pos.push([t0 + i * 2 / FPS, [W / 2 + k, H / 2 + ((i % 2 === 0) ? 0.12 : 0.9) * k]]);
            rot.push([t0 + i * 2 / FPS, DECAI[i] * 1.3 * forca * -lado]);
        }
        if (saida) {
            pos.push([t1 - 4 / FPS, [W / 2, H / 2]]);
            pos.push([t1, [W / 2, H / 2 + 55]]);
        }
        chaves(tr(l, "ADBE Position"), pos);
        chaves(tr(l, "ADBE Rotate Z"), rot);
        // zoom lento: um round entra, o outro sai
        chaves(tr(l, "ADBE Scale"), (n % 4 < 2) ?
            [[t0, [ZOOM, ZOOM]], [t1, [ZOOM + 5, ZOOM + 5]]] :
            [[t0, [ZOOM + 5, ZOOM + 5]], [t1, [ZOOM, ZOOM]]]);
        try {
            var b = l.property("ADBE Effect Parade").addProperty("ADBE Motion Blur");
            chaves(b.property("ADBE Motion Blur-0001"), [[t0, 90], [t0 + 2 / FPS, 45 * lado], [t0 + 4 / FPS, 90]]);
            chaves(b.property("ADBE Motion Blur-0002"), [[t0, 70 * forca], [t0 + 6 / FPS, 26 * forca], [t0 + 13 / FPS, 0]]);
        } catch (e) {}
        return l;
    }

    // ===== INTRO =====
    var c = novaComp("00_INTRO", W, H, DROP + 0.2), L;
    dividido(c, "a_intro", "l_intro");
    texto(c, "VERSUS", W / 2, H / 2 + 15, 44, [1, 1, 1], 300);
    texto(c, NOME_A, W / 2, H / 2 - 70, 56, COR_A, 40);
    texto(c, NOME_L, W / 2, H / 2 + 105, 56, COR_L, 40);
    texto(c, VERSAO_L, W / 2, H / 2 + 145, 26, [1, 1, 1], 200);
    L = main.layers.add(c);
    L.outPoint = noFrame(DROP);
    chaves(tr(L, "ADBE Scale"), [[0, [100, 100]], [DROP - 0.35, [106, 106]], [DROP, [122, 122]]]);
    chaves(tr(L, "ADBE Opacity"), [[0, 0], [0.45, 100]]);

    // ===== ROUNDS =====
    var pa = 0, pl = 0, r, t, m, v, cor, mini;
    for (r = 0; r < ROUNDS.length; r++) {
        t = DROP + r * 2 * BATIDA;
        m = (r < ROUNDS.length / 2) ? "1" : "2";
        mini = (r < 9 ? "0" : "") + (r + 1);
        c = novaComp(mini + "_CAT_" + ROUNDS[r][0], W, H, 1);
        dividido(c, "a_cat" + m, "l_cat" + m);
        texto(c, ROUNDS[r][0], W / 2, H / 2 + 17, 48, [1, 1, 1], 60);
        segmento(c, t, t + BATIDA, 0.6, r * 2, true);

        v = ROUNDS[r][1];
        cor = (v === "A") ? COR_A : COR_L;
        if (v === "A") { pa++; } else { pl++; }
        c = novaComp(mini + "_WIN_" + v, W, H, 1);
        fundo(c, (v === "A" ? "a_win" : "l_win") + m, cor);
        vinheta(c);
        texto(c, (v === "A") ? NOME_A : NOME_L, W / 2, H * 0.64, 60, cor, 40);
        texto(c, pa + " - " + pl, W / 2, H * 0.64 + 58, 42, [1, 1, 1], 60);
        segmento(c, t + BATIDA, t + 2 * BATIDA, ROUNDS[r][2], r * 2 + 1, r !== ROUNDS.length - 1);
    }

    // ===== FINAL =====
    var tf = noFrame(DROP + ROUNDS.length * 2 * BATIDA);
    c = novaComp("99_FINAL", W, H, 3);
    fundo(c, "a_final", COR_A);
    vinheta(c);
    texto(c, NOME_A, W / 2, H * 0.62, 64, COR_A, 40);
    texto(c, DIFF, W / 2, H * 0.62 + 64, 50, [1, 1, 1], 120);
    texto(c, pa + " - " + pl, W / 2, H * 0.62 + 116, 36, [1, 1, 1], 60);
    L = main.layers.add(c);
    L.startTime = tf; L.inPoint = tf; L.outPoint = FIM;
    chaves(tr(L, "ADBE Scale"), [[tf, [112, 112]], [FIM, [100, 100]]]);
    chaves(tr(L, "ADBE Opacity"), [[FIM - 0.35, 100], [FIM, 0]]);

    // ===== LUZ: estouro em cada batida, flash vermelho no drop e na metade =====
    var i, tb, vit;
    for (i = 0; i < ROUNDS.length * 2; i++) {
        tb = noFrame(DROP + i * BATIDA);
        vit = (i % 2 === 1);
        cor = (vit && ROUNDS[(i - 1) / 2][1] === "L") ? COR_L : [1, 1, 1];
        luz(cor, "luz_" + (i + 1), tb, BlendingMode.ADD, [[tb, vit ? 62 : 34], [tb + 0.1, vit ? 34 : 15], [tb + 0.45, 0]]);
    }
    var meio = noFrame(DROP + ROUNDS.length * BATIDA), d = noFrame(DROP);
    luz(COR_A, "flash_drop", d - 0.2, BlendingMode.NORMAL, [[d - 0.2, 0], [d, 100], [d + 0.22, 0]]);
    luz(COR_A, "flash_metade", meio - 0.13, BlendingMode.NORMAL, [[meio - 0.13, 0], [meio, 100], [meio + 0.25, 0]]);
    luz([1, 1, 1], "flash_final", tf, BlendingMode.NORMAL, [[tf, 100], [tf + 0.4, 0]]);

    // ===== MUSICA =====
    var mus = achar("musica");
    if (mus) { L = main.layers.add(mus); L.startTime = 0; L.moveToEnd(); }

    main.openInViewer();
    app.endUndoGroup();
    alert("Pronto! Placar final: " + pa + " x " + pl +
        (faltando.length ? "\n\nFaltaram estes arquivos:\n" + faltando.join("\n") : "\n\nTodos os arquivos foram encontrados."));
})();
