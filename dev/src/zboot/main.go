// Сталкер: Зона — загрузчик лаунчера (один exe): ставит Java при первом запуске и открывает лаунчер.
package main

import (
	"crypto/sha1"
	"encoding/json"
	"strconv"
	"encoding/base64"
	"unicode/utf16"
	"archive/zip"
	"bytes"
	_ "embed"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

//go:embed ZoneLauncher.jar
var launcherJar []byte


const jreURL = "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jre/hotspot/normal/eclipse"

var (
	user32     = syscall.NewLazyDLL("user32.dll")
	messageBox = user32.NewProc("MessageBoxW")
)

func msg(text string, flags uintptr) {
	t, _ := syscall.UTF16PtrFromString(text)
	c, _ := syscall.UTF16PtrFromString("Escape from Zone")
	messageBox.Call(0, uintptr(unsafe.Pointer(t)), uintptr(unsafe.Pointer(c)), flags)
}

func fail(err error) { msg("Ошибка: "+err.Error()+"\n\nПроверь интернет и запусти ещё раз.", 0x10); os.Exit(1) }

func writeIfChanged(p string, data []byte) error {
	if old, err := os.ReadFile(p); err == nil && bytes.Equal(old, data) {
		return nil
	}
	return os.WriteFile(p, data, 0o644)
}

func installJava(dst string) error {
	resp, err := http.Get(jreURL)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return fmt.Errorf("загрузка Java: HTTP %d", resp.StatusCode)
	}
	tmp := dst + ".zip"
	f, err := os.Create(tmp)
	if err != nil {
		return err
	}
	if _, err = io.Copy(f, resp.Body); err != nil {
		f.Close()
		return err
	}
	f.Close()
	defer os.Remove(tmp)
	zr, err := zip.OpenReader(tmp)
	if err != nil {
		return err
	}
	defer zr.Close()
	part := dst + ".part"
	os.RemoveAll(part)
	for _, zf := range zr.File {
		name := zf.Name
		if i := strings.Index(name, "/"); i >= 0 { // убираем верхнюю папку jdk-17...-jre/
			name = name[i+1:]
		}
		if name == "" {
			continue
		}
		out := filepath.Join(part, filepath.FromSlash(name))
		if !strings.HasPrefix(out, part) {
			continue
		}
		if zf.FileInfo().IsDir() {
			os.MkdirAll(out, 0o755)
			continue
		}
		os.MkdirAll(filepath.Dir(out), 0o755)
		r, err := zf.Open()
		if err != nil {
			return err
		}
		w, err := os.Create(out)
		if err != nil {
			r.Close()
			return err
		}
		_, err = io.Copy(w, r)
		w.Close()
		r.Close()
		if err != nil {
			return err
		}
	}
	if !complete(part) {
		return fmt.Errorf("Java распаковалась не полностью")
	}
	os.RemoveAll(dst)
	return os.Rename(part, dst)
}

// Java целиком на месте (а не обрывок прошлой установки)
func complete(dir string) bool {
	for _, f := range []string{"bin/javaw.exe", "bin/java.exe", "bin/server/jvm.dll", "lib/modules", "lib/security/cacerts", "conf/security/java.security"} {
		if _, err := os.Stat(filepath.Join(dir, filepath.FromSlash(f))); err != nil {
			return false
		}
	}
	return true
}

func main() {
	// только одна копия загрузчика одновременно
	lock := filepath.Join(os.TempDir(), "stalker-zone-boot.lock")
	if lf, err := os.OpenFile(lock, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644); err == nil {
		lf.Close()
		defer os.Remove(lock)
	} else if st, e2 := os.Stat(lock); e2 == nil && time.Since(st.ModTime()) < 3*time.Minute {
		return
	} else {
		os.Remove(lock)
	}
	app := os.Getenv("APPDATA")
	if app == "" {
		app, _ = os.UserHomeDir()
	}
	data := filepath.Join(app, ".stalker-zone")
	ldir := filepath.Join(data, "launcher")
	if err := os.MkdirAll(ldir, 0o755); err != nil {
		fail(err)
	}
	jar := filepath.Join(ldir, "ZoneLauncher.jar")
	if err := writeIfChanged(jar, launcherJar); err != nil {
		fail(err)
	}
	updateJar(jar)
	installSelf(data)
	cfg := "https://raw.githubusercontent.com/tvinktvink50gg-ui/escape-from-zone-/main/manifest.json"
	if err := writeIfChanged(filepath.Join(ldir, "zone-launcher.cfg"), []byte(cfg)); err != nil {
		fail(err)
	}
	rt := filepath.Join(data, "runtime")
	javaw := filepath.Join(rt, "bin", "javaw.exe")
	if !complete(rt) && complete(rt+".part") { // докачанная, но не переименованная Java
		os.RemoveAll(rt)
		os.Rename(rt+".part", rt)
	}
	if !complete(rt) {
		msg("Первый запуск: сейчас скачается Java (около 45 МБ).\nЭто займёт около минуты, потом откроется лаунчер.", 0x40)
		if err := installJava(rt); err != nil {
			fail(err)
		}
	}
	cmd := exec.Command(javaw, "-jar", jar)
	cmd.Dir = ldir
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if err := cmd.Start(); err != nil {
		fail(err)
	}
	time.Sleep(2 * time.Second)
}

// installSelf кладёт копию загрузчика в папку игры и один раз создаёт ярлык «Сталкер Зона» на рабочем столе.
func installSelf(data string) {
	self, err := os.Executable()
	if err != nil {
		return
	}
	inst := filepath.Join(data, "StalkerZone.exe")
	if !strings.EqualFold(filepath.Clean(self), filepath.Clean(inst)) {
		if b, err := os.ReadFile(self); err == nil {
			writeIfChanged(inst, b)
		}
	}
	marker := filepath.Join(data, "launcher", "shortcut2.done")
	if b, err := os.ReadFile(marker); err == nil {
		if _, err := os.Stat(strings.TrimSpace(string(b))); err == nil {
			return // ярлык на месте
		}
	}
	ps := "$d=[Environment]::GetFolderPath('Desktop');Remove-Item -LiteralPath ([IO.Path]::Combine($d,'Сталкер Зона.lnk')) -ErrorAction SilentlyContinue;" +
		"$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine($d,'Escape from Zone.lnk'));" +
		"$s.TargetPath='" + inst + "';$s.WorkingDirectory='" + data + "';$s.IconLocation='" + inst + ",0';$s.Description='Escape from Zone';$s.Save();Write-Output $s.FullName"
	u := utf16.Encode([]rune(ps))
	b := make([]byte, len(u)*2)
	for i, c := range u {
		b[2*i] = byte(c)
		b[2*i+1] = byte(c >> 8)
	}
	cmd := exec.Command("powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand", base64.StdEncoding.EncodeToString(b))
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if out, err := cmd.Output(); err == nil {
		os.WriteFile(marker, []byte(strings.TrimSpace(string(out))), 0o644)
	}
}

// updateJar скачивает свежий ZoneLauncher.jar, если в манифесте указана новая версия (лаунчер обновляется сам).
func updateJar(jar string) {
	c := &http.Client{Timeout: 10 * time.Second}
	r, err := c.Get("https://raw.githubusercontent.com/tvinktvink50gg-ui/escape-from-zone-/main/manifest.json?t=" + strconv.FormatInt(time.Now().Unix(), 10))
	if err != nil {
		return
	}
	defer r.Body.Close()
	var m struct {
		Launcher struct {
			URL  string `json:"url"`
			Sha1 string `json:"sha1"`
		} `json:"launcher"`
	}
	if r.StatusCode != 200 || json.NewDecoder(r.Body).Decode(&m) != nil || m.Launcher.URL == "" {
		return
	}
	if cur, err := os.ReadFile(jar); err == nil && fmt.Sprintf("%x", sha1.Sum(cur)) == strings.ToLower(m.Launcher.Sha1) {
		return
	}
	c.Timeout = 60 * time.Second
	r2, err := c.Get(m.Launcher.URL)
	if err != nil {
		return
	}
	defer r2.Body.Close()
	b, err := io.ReadAll(r2.Body)
	if err != nil || r2.StatusCode != 200 || fmt.Sprintf("%x", sha1.Sum(b)) != strings.ToLower(m.Launcher.Sha1) {
		return
	}
	os.WriteFile(jar+".new", b, 0o644)
	os.Rename(jar+".new", jar)
}
