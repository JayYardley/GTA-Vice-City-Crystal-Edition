#!/usr/bin/env python3
"""
Crystal Edition modpack bundler.

Compares a stock Vice City folder with a modded copy and builds a new folder that holds
only the files that differ (changed) or do not exist in stock (new), with the same
folder structure. Drop that folder into /modpacks/ on the Xbox.

Usage
    python ModpackBundler.py STOCK_DIR MOD_DIR [OUT_DIR] [--name NAME] [--keep-xbe] [--dry-run]
    python ModpackBundler.py                       (no arguments: opens the window - just double-click it)

OUT_DIR defaults to ./<NAME> next to this script (NAME defaults to the mod folder name).
Nothing in STOCK_DIR or MOD_DIR is ever modified. An existing OUT_DIR is refused unless empty.

Writes next to the bundle (not inside it):  <NAME>-pack-files.txt   (changed / new / missing report)
"""
import argparse
import hashlib
import os
import shutil
import sys

# Files that are never part of a pack. default.xbe: Crystal supplies its own build.
SKIP_NAMES = {'default.xbe', 'thumbs.db', 'desktop.ini', '.ds_store'}
SKIP_SUFFIXES = ('.xbe',)  # any other XBE in the mod folder is a launcher, not pack content
SKIP_DIR_NAMES = {'__macosx', '.git', 'tdata', 'udata'}


def sha256(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def walk(root):
    """{lowercase relative path: (real relative path, absolute path, size)}"""
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d.lower() not in SKIP_DIR_NAMES]
        for fn in fns:
            ap = os.path.join(dp, fn)
            rel = os.path.relpath(ap, root)
            out[rel.replace('/', '\\').lower()] = (rel, ap, os.path.getsize(ap))
    return out


def fmt(n):
    for u in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or u == 'GB':
            return '%d %s' % (n, u) if u == 'B' else '%.1f %s' % (n, u)
        n /= 1024.0


class Err(Exception):
    pass


def run(stock, mod, out=None, name=None, keep_xbe=False, dry_run=False, log=print):
    for p in (stock, mod):
        if not p or not os.path.isdir(p):
            raise Err('Not a folder: %s' % p)
    if os.path.samefile(stock, mod):
        raise Err('Stock and mod folders are the same folder.')
    name = name or os.path.basename(os.path.normpath(mod)) or 'ModPack'
    here = os.path.dirname(os.path.abspath(__file__))
    out = out or os.path.join(here, name)
    if not dry_run and os.path.exists(out) and os.listdir(out):
        raise Err('Output folder exists and is not empty: %s' % out)

    log('Scanning stock : %s' % stock)
    S = walk(stock)
    log('Scanning mod   : %s' % mod)
    M = walk(mod)
    log('%d stock files, %d mod files. Comparing...' % (len(S), len(M)))

    changed, new, same, skipped = [], [], 0, []
    for i, (k, (rel, ap_, size)) in enumerate(sorted(M.items()), 1):
        base = os.path.basename(rel).lower()
        if base in SKIP_NAMES or (not keep_xbe and base.endswith(SKIP_SUFFIXES)):
            skipped.append(rel)
            continue
        if k not in S:
            new.append((rel, size))
            continue
        srel, sap, ssize = S[k]
        if ssize != size or sha256(sap) != sha256(ap_):
            changed.append((rel, size, ssize))
        else:
            same += 1
        if i % 200 == 0:
            log('  %d / %d' % (i, len(M)))
    missing = sorted(S[k][0] for k in S if k not in M and os.path.basename(k).lower() not in SKIP_NAMES)

    total = sum(s for _, s, *_ in changed) + sum(s for _, s in new)
    log('\nChanged: %d   New: %d   Identical: %d   Skipped: %d   Missing from mod: %d'
          % (len(changed), len(new), same, len(skipped), len(missing)))
    log('Pack size: %s' % fmt(total))

    # --- sanity warnings -------------------------------------------------------------
    warn = []
    sel = {r.replace('/', '\\').lower() for r, *_ in changed} | {r.replace('/', '\\').lower() for r, _ in new}
    for d, i_ in (('models\\gta3.dir', 'models\\gta3.img'), ('anim\\cuts.dir', 'anim\\cuts.img')):
        if (d in sel) != (i_ in sel):
            miss = i_ if d in sel else d
            if miss in M:
                rel, _, size = M[miss]
                new.append((rel, size))
                sel.add(miss)
                warn.append('%s differs but its pair did not; added %s so the pair ships together.' % (d if miss == i_ else i_, rel))
            else:
                warn.append('%s is in the pack but its pair is missing from the mod folder.' % (d if miss == i_ else i_))
    all_sel = [r for r, *_ in changed] + [r for r, _ in new]
    has_ui = any(r.lower().startswith('neo\\userinterface') for r in all_sel)
    if not has_ui and any(r.lower().endswith(('hud.txd', 'fonts.txd')) for r in all_sel):
        warn.append('hud.txd / fonts.txd changed but no neo\\UserInterface files did: if the mod restyles menus, '
                    'its UI texture edits must be in the pack too.')
    if not changed and not new:
        warn.append('No differences found - are the folders the right way round?')
    if missing and len(missing) > len(S) * 0.5:
        warn.append('Over half of the stock files are missing from the mod folder: this looks like a partial copy, '
                    'not a full modded install. Only files present in BOTH are compared.')
    for w in warn:
        log('WARNING: ' + w)

    # --- report ---------------------------------------------------------------------
    rep = os.path.join(os.path.dirname(os.path.abspath(out)), '%s-pack-files.txt' % name)
    lines = ['%s: files that differ from stock (include all of these, keep the folder structure)' % name, '']
    lines.append('CHANGED (%d)' % len(changed))
    lines += ['  \\%-48s %12d bytes (stock %d)' % (r, s, ss) for r, s, ss in [(r.replace('/', '\\'), s, ss) for r, s, ss in changed]]
    lines += ['', 'NEW (%d)' % len(new)]
    lines += ['  \\%-48s %12d bytes' % (r, s) for r, s in [(r.replace('/', '\\'), s) for r, s in new]]
    if missing:
        lines += ['', 'IN STOCK BUT NOT IN THE MOD FOLDER (%d) - not part of the pack, listed for information' % len(missing)]
        lines += ['  \\' + r for r in missing[:200]] + (['  ...'] if len(missing) > 200 else [])
    if skipped:
        lines += ['', 'SKIPPED (%d)' % len(skipped)] + ['  \\' + r for r in skipped]
    if warn:
        lines += ['', 'WARNINGS'] + ['  ' + w for w in warn]
    lines += ['', 'Not in the pack: default.xbe (Crystal supplies its own build).']

    if dry_run:
        log('\n'.join(lines[:60]))
        return out
    os.makedirs(out, exist_ok=True)
    for rel, *_ in changed + [(r, s) for r, s in new]:
        src = os.path.join(mod, rel)
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    with open(rep, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    log('\nBundle : %s' % out)
    log('Report : %s' % rep)
    return out


def cli(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stock')
    ap.add_argument('mod')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--name', help='pack name (default: mod folder name)')
    ap.add_argument('--keep-xbe', action='store_true', help='also bundle .xbe files (default: skipped)')
    ap.add_argument('--dry-run', action='store_true', help='report only, copy nothing')
    a = ap.parse_args(argv)
    try:
        run(a.stock, a.mod, a.out, a.name, a.keep_xbe, a.dry_run)
    except Err as e:
        sys.exit(str(e))


def gui():
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk

    root = tk.Tk()
    root.title('Crystal Modpack Bundler')
    root.geometry('820x560')
    v = {k: tk.StringVar() for k in ('stock', 'mod', 'out', 'name')}
    keep = tk.BooleanVar()
    dry = tk.BooleanVar()
    frm = ttk.Frame(root, padding=10)
    frm.pack(fill='x')
    frm.columnconfigure(1, weight=1)

    def pick(key):
        p = filedialog.askdirectory(title='Select folder')
        if p:
            v[key].set(os.path.normpath(p))
            if key == 'mod' and not v['name'].get():
                v['name'].set(os.path.basename(os.path.normpath(p)))
            if key == 'mod' and not v['out'].get():
                v['out'].set(os.path.join(os.path.dirname(os.path.normpath(p)), v['name'].get() + '-pack'))

    rows = (('Stock Vice City folder', 'stock'), ('Modded folder', 'mod'), ('Output folder', 'out'))
    for i, (lab, k) in enumerate(rows):
        ttk.Label(frm, text=lab).grid(row=i, column=0, sticky='w', pady=3)
        ttk.Entry(frm, textvariable=v[k]).grid(row=i, column=1, sticky='ew', padx=6)
        ttk.Button(frm, text='Browse...', command=lambda k=k: pick(k)).grid(row=i, column=2)
    ttk.Label(frm, text='Pack name').grid(row=3, column=0, sticky='w', pady=3)
    ttk.Entry(frm, textvariable=v['name']).grid(row=3, column=1, sticky='ew', padx=6)
    opt = ttk.Frame(frm)
    opt.grid(row=4, column=1, sticky='w')
    ttk.Checkbutton(opt, text='Preview only (copy nothing)', variable=dry).pack(side='left')
    ttk.Checkbutton(opt, text='Include .xbe files', variable=keep).pack(side='left', padx=12)
    btn = ttk.Button(frm, text='Build pack')
    btn.grid(row=4, column=2)
    box = scrolledtext.ScrolledText(root, font=('Consolas', 9), state='disabled')
    box.pack(fill='both', expand=True, padx=10, pady=(0, 10))

    def log(msg=''):
        def w():
            box.config(state='normal')
            box.insert('end', str(msg) + '\n')
            box.see('end')
            box.config(state='disabled')
        root.after(0, w)

    def work():
        try:
            out = run(v['stock'].get().strip(), v['mod'].get().strip(), v['out'].get().strip() or None,
                      v['name'].get().strip() or None, keep.get(), dry.get(), log)
            log('\nDone.')
        except Err as e:
            log('ERROR: %s' % e)
            root.after(0, lambda: messagebox.showerror('Bundler', str(e)))
        except Exception as e:
            log('ERROR: %r' % e)
        root.after(0, lambda: btn.config(state='normal'))

    def go():
        btn.config(state='disabled')
        box.config(state='normal')
        box.delete('1.0', 'end')
        box.config(state='disabled')
        threading.Thread(target=work, daemon=True).start()

    btn.config(command=go)
    root.mainloop()


if __name__ == '__main__':
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
    else:
        gui()
