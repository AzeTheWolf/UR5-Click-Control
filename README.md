# UR5 Click Control
Paczka ROS 2 (Humble), która pozwala sterować ramieniem robota **UR5e** na dwa sposoby:
- **kliknięciem w okno z obrazem z kamery** – kliknięcie nad linią środka podnosi ramię, kliknięcie pod linią je opuszcza,
- **markerem ArUco** – pokazanie markera w górnej połowie obrazu podnosi ramię, w dolnej je opuszcza.
Robot może być prawdziwy albo symulowany w URSim. Cały projekt jest uruchamialny za pomocą jednego pliku launch, a także w Dockerze.

## Jak to działa
```
usb_cam --/image_raw -> click_interface -|
                    |-> aruco_detector --|--/point -> ur5_controller -> /scaled_joint_trajectory_controller/joint_trajectory -> UR5e
                                                           ^
                                                           |-- /joint_states <- ur_robot_driver
```
Przewodnik po dostępnych node'ach programowych:
| Node | Wejście | Wyjście | Co robi |
|---|---|---|---|
| `click_interface` | `/image_raw` | `/point` | Okno z podglądem kamery i linią środka. Po kliknięciu wysyła `geometry_msgs/Point` (x, y kliknięcia, z = wysokość okna). |
| `aruco_detector` | `/image_raw` | `/point` | Wykrywa marker ArUco (słownik `DICT_4X4_50`) i wysyła jego środek (z = wysokość obrazu). |
| `ur5_controller` | `/point`, `/joint_states` | `/scaled_joint_trajectory_controller/joint_trajectory` | Porównuje `y` z połową wysokości i wysyła trajektorię do robota. |

`ur5_controller` ma dwa tryby pracy z możliwością ich wyboru za pomocą parametru `mode`:
- `lift` (domyślny) - ruch stawu `shoulder_lift_joint`, czyli ruch ramienia w górę lub w dół,
- `pan` - obrót podstawy (`shoulder_pan_joint`) ruch obrotowy o stały kąt w lewo lub w prawo.
Ustawione dane przewidują jeden ruch (pojedyńcze naciśnięcie) to krok 0.2 rad wykonywany w  przeciągu 2s. Kliknięcia wykonywane w trakcie ruchu są pomijane, a ruch jest ograniczony limitami zawartymi w `params.yaml`.

## Struktura repozytorium
```
UR5-Click-Control/
|-- docker/                      # obraz Dockera, skrypty i plik Compose
|-- resources/
|   |-- aruco_4x4_50_id0.png     # marker do wydruku
|-- src/ur5_click_control/       # paczka ROS 2
    |-- config/params.yaml       # parametry node'ów
    |-- launch/ur5_click_control.launch.py
    |-- ur5_click_control/       # kod node'ów
        |-- click_interface.py
        |-- aruco_detector.py
        |-- ur5_controller.py
```

## Wymagania
- Ubuntu 22.04 i ROS 2 Humble (`ros-humble-desktop`),
- sterownik UR, kamera i OpenCV:

  ```bash
  sudo apt install ros-humble-ur-robot-driver ros-humble-usb-cam ros-humble-cv-bridge python3-opencv
  ```
- Docker (do uruchomienia symulatora URSim),
- kamera internetowa (opcjonalnie – bez niej okno pokazuje samo tło z linią wyznaczającą granicę pomiędzy górną i dolną częścią okna).

## Instalacja
```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com/AzeTheWolf/UR5-Click-Control.git
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install --packages-select ur5_click_control
source install/setup.bash
```

Aby uniknąć potrzeby wpisywania `source` w każdym terminalu należy użyć komendy:
```bash
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
```

## Uruchomienie projektu w instrukcji krokowej:

### 1.Symulator robota
W pierwszym terminalu:

```bash
ros2 run ur_client_library start_ursim.sh -m ur5e
```
Symulator startuje pod adresem `192.168.56.101` i ma już zainstalowany URCap External Control.

### 2.Przygotowanie robota w PolyScope
1. Otwórz w przeglądarce http://192.168.56.101:6080/vnc.html i kliknij **Connect**.
2. Kliknij czerwony przycisk w lewym dolnym rogu, potem **ON** i **START**. Poczekaj, aż status zmieni się na **Normal**, i zamknij okno.
3. Utwórz nowy program, w zakładce **URCaps** dodaj węzeł **External Control** i sprawdź, czy Host IP to `192.168.56.1`, a port `50002`.
4. Zapisz program, żeby uniknąć potrzeby jego ponownego tworzenia za każdym razem przy uruchamianiu robota.

### 3.Uruchomienie projektu
W drugim terminalu:

```bash
ros2 launch ur5_click_control ur5_click_control.launch.py
```
Launch uruchamia kamerę (`usb_cam`), `click_interface`, `ur5_controller` oraz sterownik UR z RViz. Poczekaj, aż sterownik przestanie wypisywać nowe komunikaty.

### 4.Połączenie z robotem
W PolyScope naciśnij **Play** przy programie z External Control. W terminalu z launchem powinien pojawić się komunikat:

```
Robot connected to reverse interface. Ready to receive control commands.
```

### 5.Sterowanie
Klikaj w oknie `click_interface`:
- nad linią środka – w celu podniesienia ramienia w górę,
- pod linią – w celu opuszczenia ramienia w dół.
Robot startuje z ramieniem w pionie, czyli w górnym limicie, więc pierwszy ruch najlepiej wykonać w dół. Każdy ruch jest widoczny w logu `ur5_controller`, w RViz i w PolyScope.

### Uruchamianie node'ów osobno (do testów)
```bash
ros2 run usb_cam usb_cam_node_exe
ros2 run ur5_click_control click_interface
ros2 run ur5_click_control aruco_detector
ros2 run ur5_click_control ur5_controller
```

Podgląd tego, co wysyłają node'y:
```bash
ros2 topic echo /point
ros2 topic echo /scaled_joint_trajectory_controller/joint_trajectory
```

## Sterowanie markerem ArUco
1. Wydrukuj albo otwórz na telefonie `resources/aruco_4x4_50_id0.png` (słownik `DICT_4X4_50`, ID 0).
2. Uruchom launch w trybie ArUco:

   ```bash
   ros2 launch ur5_click_control ur5_click_control.launch.py input:=aruco
   ```
3. Pokaż marker kamerze. W oknie detektora pojawi się obrys markera i jego środek. Marker nad środkiem obrazu podnosi ramię, a pod środkiem je opuszcza. Komenda jest wysyłana nie częściej niż co 0.5s.

## Argumenty launcha i parametry

Lista dostępnych argumentów pliku launch oraz parametrów programowych:
| Argument | Domyślnie | Opis |
|---|---|---|
| `ur_type` | `ur5e` | Model robota (`ur5` dla serii CB3) |
| `robot_ip` | `192.168.56.101` | Adres robota lub URSim |
| `launch_driver` | `true` | Czy uruchomić `ur_robot_driver` |
| `launch_rviz` | `true` | Czy uruchomić RViz |
| `use_camera` | `true` | Czy uruchomić `usb_cam` |
| `input` | `click` | Źródło komend: `click` albo `aruco` |
| `mode` | `lift` | Ruch: `lift` (góra/dół) albo `pan` (obrót podstawy) |
| `params_file` | `config/params.yaml` | Plik z parametrami node'ów |

Przykłady różnych dostępnych wywołań pliku launch:
```bash
ros2 launch ur5_click_control ur5_click_control.launch.py mode:=pan
ros2 launch ur5_click_control ur5_click_control.launch.py launch_rviz:=false
ros2 launch ur5_click_control ur5_click_control.launch.py use_camera:=false
```
Pozostałe ustawienia znajdują się w `src/ur5_click_control/config/params.yaml`: krok ruchu (`step`), czas ruchu (`move_duration`), limity stawów, rozmiar okna i częstotliwość komend z ArUco.

## Docker

Obraz zawiera ROS 2 Humble, sterownik UR, `usb_cam` i zbudowaną paczkę. Na komputerze wystarczy Docker – ROS nie jest potrzebny.

### Budowanie obrazu
Z głównego folderu repozytorium:

```bash
./docker/build.sh
```
Pierwsze budowanie trwa od kilku do nawet kilkunastu minut. Po każdej zmianie w kodzie trzeba je powtórzyć!

### Wariant 1: skrypty

1. Symulator (terminal 1):

   ```bash
   ./docker/start_ursim.sh UR5
   ```

   Skrypt sam pobiera URCap External Control. Robota przygotowujesz tak samo jak w kroku 2 (http://192.168.56.101:6080/vnc.html).

2. Projekt (terminal 2):

   ```bash
   ./docker/run.sh
   ```

   Argumenty launcha można dopisać na końcu, np. `./docker/run.sh input:=aruco`. Polecenie `./docker/run.sh bash` otwiera zamiast tego terminal w kontenerze, a kolejny terminal w tym samym kontenerze daje `docker exec -it ur5_click_control bash`.

3. W PolyScope naciśnij **Play**.

### Wariant 2: Docker Compose

Plik `docker/docker-compose.yaml` uruchamia symulator i projekt (w trybie ArUco) w osobnych kontenerach jednym poleceniem.

1. Pobierz URCap (plik nie jest trzymany w repozytorium):

   ```bash
   curl -L -o docker/urcaps/externalcontrol-1.0.5.urcap \
     https://github.com/UniversalRobots/Universal_Robots_ExternalControl_URCap/releases/download/v1.0.5/externalcontrol-1.0.5.urcap
   ```

2. Zbuduj obraz (`./docker/build.sh`), zezwól kontenerom na otwieranie okien i uruchom całość:

   ```bash
   xhost +local:root
   docker compose -f docker/docker-compose.yaml up
   ```

3. Otwórz PolyScope pod adresem http://localhost:6080/vnc.html. Przy pierwszym uruchomieniu zainstaluj URCap: menu -> **Settings** -> **System** -> **URCaps** -> **+** -> plik `externalcontrol-1.0.5.urcap` z folderu `programs` -> **Restart**.
4. Włącz robota (ON -> START), w węźle External Control ustaw Host IP na `127.0.0.1` i naciśnij **Play**.
5. Zatrzymanie: `Ctrl+C`, a potem `docker compose -f docker/docker-compose.yaml down`.

Plik Compose rezerwuje kartę graficzną NVIDIA i przekazuje kamery `/dev/video0` oraz `/dev/video1`. Na komputerze bez NVIDIA (np. w maszynie wirtualnej) należy usunąć z niego sekcję `deploy`, a na komputerze z jedną kamerą – nieistniejące urządzenie z listy `devices`.

## Rozwiązywanie potencjalnych problemów

Podczas testowania projektu można spotkać się z kilkoma częstymi błędami. W przypadku takiej sytuacji proszę skorzystać z jednej z poniższych propozycji:

| Objaw | Przyczyna i rozwiązanie |
|---|---|
| `Brak /joint_states - czy sterownik UR dziala?` | Sterownik UR nie działa albo nie połączył się z robotem. Sprawdź terminal z launchem. |
| PolyScope: `connection refused` po naciśnięciu Play | Sterownik nie nasłuchuje. Najpierw uruchom launch i poczekaj na koniec komunikatów, dopiero potem naciśnij Play. |
| Robot nie reaguje na kliknięcia | Program External Control nie jest uruchomiony (Play) albo robot jest w limicie ruchu w danym kierunku (komunikat w logu). |
| Brak obrazu z kamery | Sprawdź `ls /dev/video*`. W przypadku korzystania z maszyny wirtualnej kamerę często trzeba przekazać w ustawieniach np. w programie "VirtualBox". |
| `cannot open display` w Dockerze | Wpisz `xhost +local:root` w sesji graficznej. |
| Zawieszanie RViz przy uruchomieniu za pomocą maszyny wirtualnej | Uruchom z `launch_rviz:=false` lub ustaw `export LIBGL_ALWAYS_SOFTWARE=1`. |
| Host nie widzi tematów z kontenera | Ustaw tę samą wartość `ROS_DOMAIN_ID` w obu miejscach. |

## Autorzy

- **Ludwik Cichoń** ([@Ludok05](https://github.com/Ludok05)) – `ur5_controller`, obraz Dockera i skrypty uruchomieniowe, dokumentacja
- **Igor Dąbek** ([@AzeTheWolf](https://github.com/AzeTheWolf)) – `click_interface`, `aruco_detector`, plik launch, parametry, Docker Compose
