#include <windows.h>
#include <mmsystem.h>
#include <string.h>

#define AUDIO_MESSAGE 0x8477
#define RATE 22050
#define SAMPLES 1536
#define MUSIC_SAMPLES (2 * SAMPLES)
#define BUFFER_COUNT 2
#define VOICE_COUNT 4
#define AMBIENCE_VOICE (VOICE_COUNT - 1)
#define PATH_CAPACITY 260
#define INVALID_FILE ((HFILE)-1)
#define MIDI_AUTO ((UINT)-2)
#define BANK_MUSIC_COUNT 17
#define BANK_EFFECT_COUNT 104
#define BANK_ENTRY_COUNT (BANK_MUSIC_COUNT + BANK_EFFECT_COUNT)
#define BANK_MAGIC "COTWAUD1"
#define BANK_MAGIC_SIZE (sizeof(BANK_MAGIC) - 1)
#define STRINGIFY_(value) #value
#define STRINGIFY(value) STRINGIFY_(value)

struct Variants { BYTE first, count; };
#include "audio_bank.h"

enum Event {
    TITLE = 1, ORIGINAL_BEEP, SCENE, LOAD, SPELL, STEP, COMBAT,
    BOSS_ENGAGED, BOSS_DEFEATED, PLAYER_DEATH, ENDING,
    ACTION = 14, WEAPON_STRIKE, CREATURE_STRIKE, STORY = 20
};
enum Area { AREA_SILENT, AREA_TOWN, AREA_OUTDOOR, AREA_DUNGEON };
enum Weather { DRY, RAIN, SNOW };
enum Daytime { DAY, DAWN, NIGHT };
struct MidiEvent { DWORD time, message; };
struct Voice { HFILE file; DWORD remaining, started; UINT gain; };
struct BankEntry { DWORD offset, size; };
struct PcmHeader {
    char riff[4];
    DWORD riff_size;
    char wave_format[8];
    DWORD format_size;
    WORD encoding, channels;
    DWORD rate, byte_rate;
    WORD alignment, bits;
    char data[4];
    DWORD data_size;
};
typedef char PcmHeaderSizeCheck[sizeof(struct PcmHeader) == 44 ? 1 : -1];
typedef char BankEntrySizeCheck[sizeof(struct BankEntry) == 8 ? 1 : -1];
typedef char BankTrackCountCheck[TRACK_COUNT == BANK_MUSIC_COUNT + 1 ? 1 : -1];

static const char relay_class[] = "CotwAudioRedone" STRINGIFY(CHAPTER);
static const BYTE spell_cue[] = {
    CUE_HEAL, CUE_DETECT, CUE_DETECT, CUE_ARCANE, CUE_TELEPORT, CUE_SHIELD,
    CUE_DETECT, CUE_ICE, CUE_DETECT, CUE_DETECT, CUE_IDENTIFY, CUE_ARCANE,
    CUE_HEAL, CUE_ICE, CUE_HEAL, CUE_FIRE, CUE_LIGHTNING, CUE_CURSE,
    CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SLEEP,
    CUE_SLOW, CUE_TELEPORT, CUE_TELEPORT, CUE_HEAL, CUE_FIRE, CUE_LIGHTNING,
    CUE_HEAL, CUE_TRANSFORM, CUE_TRAP, CUE_ARCANE, CUE_TELEPORT, CUE_SUMMON,
    /* More Spells: Thunderclap, Haste, Slumber, Magic Map. */
    CUE_LIGHTNING, CUE_SHIELD, CUE_SLEEP, CUE_DETECT
};
/* Sounds the other Redone mods ask for, by number. */
static const BYTE mod_cue[] = {
    CUE_NONE, CUE_BOW_DRAW, CUE_BOW_SHOT, CUE_BOW_HIT, CUE_BOW_MISS, CUE_ARROWS_LOADED,
    CUE_QUEST_TAKEN, CUE_QUEST_DONE, CUE_SKILL_LEARNED, CUE_TORCH_LIGHT, CUE_TORCH_OUT
};
#define MOD_SLOTS 4
static const BYTE weather_cue[] = { CUE_NONE, CUE_RAIN, CUE_SNOW_WIND };
static const BYTE action_cue[] = {
    CUE_NONE, CUE_DOOR, CUE_DOOR_CLOSE, CUE_STAIRS, CUE_COIN, CUE_COIN,
    CUE_COIN, CUE_PICKUP, CUE_DROP, CUE_EQUIP, CUE_CHEST, CUE_LEVEL, CUE_ARROW,
    CUE_POTION, CUE_SCROLL, CUE_DRINK, CUE_FOOD, CUE_POISON, CUE_HURT
};
/* Native weapon subtypes 0–17 followed by Redone More Equipment 18–33. */
static const BYTE weapon_cue[] = {
    CUE_SWORD, CUE_BLUNT, CUE_DAGGER, CUE_BLUNT, CUE_SWORD, CUE_BLUNT,
    CUE_DAGGER, CUE_SWORD, CUE_BLUNT, CUE_BLUNT, CUE_SWORD, CUE_BLUNT,
    CUE_SWORD, CUE_SWORD, CUE_SWORD, CUE_BLUNT, CUE_SWORD, CUE_SWORD,
    CUE_SWORD, CUE_BLUNT, CUE_DAGGER, CUE_BLUNT, CUE_DAGGER, CUE_SWORD,
    CUE_DAGGER, CUE_SWORD, CUE_SWORD, CUE_BLUNT, CUE_DAGGER, CUE_SWORD,
    CUE_BLUNT, CUE_SWORD, CUE_BLUNT, CUE_SWORD
};
/* Creature template IDs follow each original roster and its More Monsters additions. */
static const BYTE creature_cue[] = {
#if CHAPTER == 1
    /* 00 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
             CUE_NONE, CUE_NONE, CUE_HUMANOID, CUE_HUMANOID,
    /* 08 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
             CUE_HUMANOID, CUE_HUMANOID, CUE_NONE, CUE_NONE,
    /* 10 */ CUE_GIANT, CUE_GIANT, CUE_GIANT, CUE_NONE,
             CUE_BEAST, CUE_BEAST, CUE_BEAST, CUE_NONE,
    /* 18 */ CUE_NONE, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
             CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
    /* 20 */ CUE_DRAGON, CUE_NONE, CUE_NONE, CUE_SLIME,
             CUE_SLIME, CUE_NONE, CUE_NONE, CUE_NONE,
    /* 28 */ CUE_NONE, CUE_NONE, CUE_SKELETON, CUE_UNDEAD,
             CUE_SPECTRAL, CUE_UNDEAD, CUE_UNDEAD, CUE_SPECTRAL,
    /* 30 */ CUE_SPECTRAL, CUE_NONE, CUE_NONE, CUE_RAT,
             CUE_BEAST, CUE_BEAST, CUE_BAT, CUE_BEAST,
    /* 38 */ CUE_BEAST, CUE_BEAST, CUE_BEAST, CUE_BEAST,
             CUE_NONE, CUE_NONE, CUE_INSECT, CUE_INSECT,
    /* 40 */ CUE_INSECT, CUE_NONE, CUE_NONE, CUE_NONE,
             CUE_NONE, CUE_NONE, CUE_NONE, CUE_STONE,
    /* 48 */ CUE_STONE, CUE_NONE, CUE_GIANT, CUE_INSECT,
             CUE_INSECT, CUE_INSECT, CUE_INSECT, CUE_BEAST,
    /* 50 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_BEAST,
             CUE_SLIME, CUE_RAT, CUE_SKELETON, CUE_SKELETON,
    /* 58 */ CUE_UNDEAD, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
             CUE_HUMANOID, CUE_BEAST, CUE_GIANT, CUE_GIANT,
    /* 60 */ CUE_ARMOR, CUE_STONE, CUE_UNDEAD, CUE_UNDEAD
#else
    /* 00 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
             CUE_HUMANOID, CUE_HUMANOID, CUE_NONE, CUE_NONE,
    /* 08 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
             CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID,
    /* 10 */ CUE_HUMANOID, CUE_NONE, CUE_NONE, CUE_GIANT,
             CUE_GIANT, CUE_GIANT, CUE_GIANT, CUE_GIANT,
    /* 18 */ CUE_GIANT, CUE_GIANT, CUE_NONE, CUE_NONE,
             CUE_NONE, CUE_BEAST, CUE_BEAST, CUE_BEAST,
    /* 20 */ CUE_NONE, CUE_NONE, CUE_NONE, CUE_DRAGON,
             CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
    /* 28 */ CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
             CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
    /* 30 */ CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
             CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_DRAGON,
    /* 38 */ CUE_DRAGON, CUE_DRAGON, CUE_DRAGON, CUE_NONE,
             CUE_NONE, CUE_NONE, CUE_NONE, CUE_NONE,
    /* 40 */ CUE_NONE, CUE_SLIME, CUE_SLIME, CUE_NONE,
             CUE_NONE, CUE_NONE, CUE_NONE, CUE_NONE,
    /* 48 */ CUE_SKELETON, CUE_UNDEAD, CUE_SPECTRAL, CUE_SPECTRAL,
             CUE_UNDEAD, CUE_UNDEAD, CUE_UNDEAD, CUE_UNDEAD,
    /* 50 */ CUE_SPECTRAL, CUE_SPECTRAL, CUE_SPECTRAL, CUE_SPECTRAL,
             CUE_NONE, CUE_NONE, CUE_NONE, CUE_NONE,
    /* 58 */ CUE_NONE, CUE_NONE, CUE_NONE, CUE_NONE,
             CUE_NONE, CUE_RAT, CUE_BEAST, CUE_BEAST,
    /* 60 */ CUE_BAT, CUE_BEAST, CUE_BEAST, CUE_BEAST,
             CUE_BEAST, CUE_BEAST, CUE_NONE, CUE_NONE,
    /* 68 */ CUE_INSECT, CUE_INSECT, CUE_INSECT, CUE_NONE,
             CUE_NONE, CUE_WIND, CUE_STONE, CUE_FIRE,
    /* 70 */ CUE_SLIME, CUE_FIRE, CUE_ICE, CUE_WIND,
             CUE_NONE, CUE_NONE, CUE_DEMON, CUE_DEMON,
    /* 78 */ CUE_DEMON, CUE_DEMON, CUE_NONE, CUE_NONE,
             CUE_NONE, CUE_NONE, CUE_STONE, CUE_STONE,
    /* 80 */ CUE_STONE, CUE_STONE, CUE_NONE, CUE_DEMON,
             CUE_GIANT, CUE_GIANT, CUE_GIANT, CUE_GIANT,
    /* 88 */ CUE_NONE, CUE_INSECT, CUE_INSECT, CUE_INSECT,
             CUE_INSECT, CUE_BEAST, CUE_HUMANOID, CUE_HUMANOID,
    /* 90 */ CUE_HUMANOID, CUE_BEAST, CUE_SLIME, CUE_RAT,
             CUE_SKELETON, CUE_SKELETON, CUE_UNDEAD, CUE_HUMANOID,
    /* 98 */ CUE_HUMANOID, CUE_HUMANOID, CUE_HUMANOID, CUE_BEAST,
             CUE_GIANT, CUE_GIANT, CUE_ARMOR, CUE_STONE,
    /* a0 */ CUE_UNDEAD, CUE_UNDEAD, CUE_UNDEAD, CUE_HUMANOID,
             CUE_BEAST, CUE_BEAST, CUE_DRAGON, CUE_DRAGON,
    /* a8 */ CUE_DRAGON, CUE_GIANT, CUE_GIANT, CUE_GIANT,
             CUE_LIGHTNING, CUE_WIND, CUE_BEAST, CUE_BEAST,
    /* b0 */ CUE_DEMON
#endif
};
static HINSTANCE instance;
static HWND relay;
static HTASK player_task;
static HMIDIOUT midi;
static HWAVEOUT wave;
static HGLOBAL score_handle;
static struct MidiEvent FAR *score;
static UINT score_count, score_position, track, area_track, area, boss, story;
static UINT map = 0xffff, defeated;
static DWORD start_time, score_duration, next_ambience, random_state;
static DWORD last_time[CUE_COUNT];
static BYTE last_clip[CUE_COUNT];
static UINT music_volume, sfx_volume, ambience_volume;
static BOOL dungeon_music, footsteps, recording, ended, failed, start_pending;
static BOOL relay_registered;
static BOOL packed_bank;
static BOOL watch_title;
static UINT prepared_buffers;
static struct Voice voices[VOICE_COUNT];
static HFILE music_file = INVALID_FILE;
static DWORD music_offset, music_size, music_remaining;
static struct BankEntry bank_entries[BANK_ENTRY_COUNT];
static WAVEHDR output[BUFFER_COUNT];
static BOOL output_music[BUFFER_COUNT];
static short pcm[BUFFER_COUNT][MUSIC_SAMPLES], input[MUSIC_SAMPLES];
static long mix[MUSIC_SAMPLES];
static char assets[PATH_CAPACITY];
static UINT mod_state, weather, weather_playing, weather_gain, weather_slot;
static DWORD weather_remaining, arrow_time;
static HFILE weather_file = INVALID_FILE;
static BOOL arrow_flies;
static UINT landing;

static void path_for(LPSTR path, LPCSTR name)
{
    lstrcpy(path, assets);
    lstrcat(path, name);
}

static void trace(const char *event, UINT value, UINT detail)
{
    HFILE file;
    char path[PATH_CAPACITY], line[90];
    if (!recording)
        return;
    path_for(path, "AUDIO.LOG");
    file = _lopen(path, OF_WRITE | OF_SHARE_DENY_WRITE);
    if (file == INVALID_FILE)
        file = _lcreat(path, 0);
    if (file != INVALID_FILE) {
        _llseek(file, 0, 2);
        wsprintf(line, "%s %u %u\r\n", (LPSTR)event, value, detail);
        _lwrite(file, line, lstrlen(line));
        _lclose(file);
    }
}

static UINT random_below(UINT limit)
{
    random_state = random_state * 1664525UL + 1013904223UL;
    return (UINT)((random_state >> 16) % limit);
}

static void close_voice(struct Voice *voice)
{
    if (voice->file != INVALID_FILE)
        _lclose(voice->file);
    voice->file = INVALID_FILE;
    voice->remaining = 0;
}

static BOOL music_in_queue(void)
{
    UINT i;
    for (i = 0; i < BUFFER_COUNT; ++i)
        if (output_music[i] && (output[i].dwFlags & WHDR_INQUEUE))
            return TRUE;
    return FALSE;
}

static void close_weather(void);

static void clear_voices(BOOL keep_music)
{
    UINT i;
    for (i = 0; i < VOICE_COUNT; ++i)
        close_voice(&voices[i]);
    if (wave && (!keep_music || !music_in_queue()) && waveOutReset(wave))
        failed = TRUE;
}

static void close_music_stream(void)
{
    if (music_file == INVALID_FILE)
        return;
    _lclose(music_file);
    music_file = INVALID_FILE;
}

static void stop_wave_music(void)
{
    close_music_stream();
    if (music_in_queue() && waveOutReset(wave))
        failed = TRUE;
}

static void stop_track(void)
{
    stop_wave_music();
    if (midi && midiOutReset(midi))
        failed = TRUE;
    if (score_handle) {
        GlobalUnlock(score_handle);
        GlobalFree(score_handle);
        score_handle = NULL;
    }
    score = NULL;
    score_count = 0;
    score_position = 0;
}

static void close_audio(void)
{
    UINT i;
    if (relay)
        KillTimer(relay, 1);
    clear_voices(FALSE);
    close_weather();
    stop_track();
    if (wave) {
        for (i = 0; i < prepared_buffers; ++i)
            waveOutUnprepareHeader(wave, &output[i], sizeof(output[i]));
        prepared_buffers = 0;
        waveOutClose(wave);
        wave = NULL;
    }
    if (midi) {
        midiOutClose(midi);
        midi = NULL;
    }
    if (relay) {
        DestroyWindow(relay);
        relay = NULL;
    }
    if (relay_registered) {
        UnregisterClass(relay_class, instance);
        relay_registered = FALSE;
    }
}

static void load_midi_track(void)
{
    char name[12], path[PATH_CAPACITY];
    HFILE file;
    UINT bytes;
    if (!midi) {
        failed = TRUE;
        return;
    }
    wsprintf(name, "T%02u.SEQ", track);
    path_for(path, name);
    file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
    if (file == INVALID_FILE) {
        failed = TRUE;
        return;
    }
    if (_lread(file, &score_duration, sizeof(score_duration)) != sizeof(score_duration) ||
        _lread(file, &score_count, sizeof(score_count)) != sizeof(score_count) ||
        !score_duration || !score_count || score_count > 8000) {
        failed = TRUE;
    } else {
        bytes = score_count * sizeof(*score);
        score_handle = GlobalAlloc(GMEM_MOVEABLE, bytes);
        if (score_handle)
            score = (struct MidiEvent FAR *)GlobalLock(score_handle);
        if (!score || _lread(file, score, bytes) != bytes)
            failed = TRUE;
    }
    _lclose(file);
    start_time = timeGetTime();
    start_pending = TRUE;
}

static BOOL load_audio_bank(void)
{
    char path[PATH_CAPACITY], magic[BANK_MAGIC_SIZE];
    LONG length;
    DWORD end = BANK_MAGIC_SIZE + sizeof(bank_entries);
    UINT i;
    HFILE file;
    BOOL valid;
    path_for(path, "REDONE.AUD");
    file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
    if (file == INVALID_FILE)
        return TRUE;
    length = _llseek(file, 0, 2);
    valid = length >= (LONG)end && _llseek(file, 0, 0) == 0 &&
        _lread(file, magic, sizeof(magic)) == sizeof(magic) &&
        !_fmemcmp(magic, BANK_MAGIC, sizeof(magic)) &&
        _lread(file, bank_entries, sizeof(bank_entries)) == sizeof(bank_entries);
    _lclose(file);
    if (valid) {
        for (i = 0; i < BANK_ENTRY_COUNT; ++i) {
            DWORD size = bank_entries[i].size;
            if (bank_entries[i].offset != end || !size || (size & 1) ||
                size > (DWORD)length - end)
                break;
            end += size;
        }
        valid = i == BANK_ENTRY_COUNT && end == (DWORD)length;
    }
    if (!valid) {
        trace("audio-bank-invalid", CHAPTER, 0);
        return FALSE;
    }
    packed_bank = TRUE;
    trace("audio-bank", BANK_ENTRY_COUNT, CHAPTER);
    return TRUE;
}

static HFILE open_bank_entry(UINT slot)
{
    char path[PATH_CAPACITY];
    HFILE file;
    LONG offset = (LONG)bank_entries[slot].offset;
    path_for(path, "REDONE.AUD");
    file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
    if (file != INVALID_FILE && _llseek(file, offset, 0) != offset) {
        _lclose(file);
        file = INVALID_FILE;
    }
    return file;
}

static BOOL open_loose_music(LPCSTR name)
{
    char path[PATH_CAPACITY];
    struct PcmHeader header;
    path_for(path, name);
    music_file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
    if (music_file == INVALID_FILE)
        return FALSE;
    if (_lread(music_file, &header, sizeof(header)) != sizeof(header) ||
        _fmemcmp(header.riff, "RIFF", 4) || _fmemcmp(header.wave_format, "WAVEfmt ", 8) ||
        header.format_size != 16 || header.encoding != WAVE_FORMAT_PCM ||
        header.channels != 1 || header.rate != RATE || header.byte_rate != RATE * 2L ||
        header.alignment != 2 || header.bits != 16 || _fmemcmp(header.data, "data", 4) ||
        !header.data_size || (header.data_size & 1) ||
        header.data_size > 0x7fffffffUL - sizeof(header) ||
        header.riff_size != header.data_size + 36 ||
        _llseek(music_file, 0, 2) != (LONG)(header.data_size + sizeof(header)) ||
        _llseek(music_file, sizeof(header), 0) != sizeof(header)) {
        _lclose(music_file);
        music_file = INVALID_FILE;
        trace("music-wav-invalid", track, 0);
        return FALSE;
    }
    music_offset = sizeof(header);
    music_size = header.data_size;
    return TRUE;
}

static BOOL open_track_music(void)
{
    char name[12];
    LPCSTR alias = NULL;
    UINT slot = track - 1;
    if (packed_bank) {
        music_file = open_bank_entry(slot);
        if (music_file == INVALID_FILE)
            return FALSE;
        music_offset = bank_entries[slot].offset;
        music_size = bank_entries[slot].size;
    } else {
        wsprintf(name, "T%02u.WAV", track);
        if (!open_loose_music(name)) {
            if (track == TRACK_TITLE)
                alias = "TITLE.WAV";
            else if (track == TRACK_HAMLET || track == TRACK_CROSSROADS)
                alias = "TOWN.WAV";
            if (!alias || !open_loose_music(alias))
                return FALSE;
        }
    }
    if (loop_start[track] >= music_size) {
        close_music_stream();
        return FALSE;
    }
    music_remaining = music_size;
    trace("music-wav", track, 0);
    return TRUE;
}

static void change_track(UINT requested)
{
    if (requested == track)
        return;
    trace("track", requested, track);
    stop_track();
    track = requested;
    if (!track || !music_volume)
        return;
    if (!open_track_music())
        load_midi_track();
}

static BOOL title_is_visible(void)
{
    HWND window, button;
    char kind[16];
    int id;
    /* Win16 Startup creates the three player controls as Buttons 1 through 3. */
    for (window = GetWindow(GetDesktopWindow(), GW_CHILD); window;
         window = GetWindow(window, GW_HWNDNEXT)) {
        if (GetWindowTask(window) != player_task || !IsWindowVisible(window) || IsIconic(window) ||
            !GetClassName(window, kind, sizeof(kind)))
            continue;
        /* A game dialog above Startup can cover it without destroying it. */
        if (!lstrcmp(kind, "#32770"))
            return FALSE;
        if (lstrcmp(kind, "Startup"))
            continue;
        if (!IsWindowEnabled(window))
            return FALSE;
        for (id = 1; id <= 3; ++id) {
            button = GetDlgItem(window, id);
            if (!button || !IsWindowVisible(button) || !IsWindowEnabled(button))
                return FALSE;
        }
        return TRUE;
    }
    return FALSE;
}

static void update_title(void)
{
    BOOL visible;
    if (!watch_title || (track != TRACK_NONE && track != TRACK_TITLE))
        return;
    visible = title_is_visible();
    if (visible != (track == TRACK_TITLE)) {
        trace("title-screen", visible, 0);
        change_track(visible ? TRACK_TITLE : TRACK_NONE);
    }
}

static void start_song(UINT looped)
{
    UINT channel;
    DWORD gain = (127U * music_volume + 50) / 100;
    if (midiOutReset(midi)) {
        failed = TRUE;
        return;
    }
    for (channel = 0; channel < 16; ++channel) {
        if (midiOutShortMsg(midi, (gain << 16) | 0x07b0UL | channel)) {
            failed = TRUE;
            return;
        }
    }
    trace("midi", track, looped);
}

static void play_midi(DWORD now)
{
    DWORD elapsed, message, gain;
    if (!score)
        return;
    elapsed = now - start_time;
    if (start_pending) {
        start_pending = FALSE;
        start_song(0);
    }
    while (!failed && score_position < score_count && score[score_position].time <= elapsed) {
        message = score[score_position++].message;
        if ((message & 0x00007ff0UL) == 0x000007b0UL) {
            gain = ((message >> 16) * music_volume + 50) / 100;
            message = (message & 0xffffUL) | (gain << 16);
        }
        if (midiOutShortMsg(midi, message))
            failed = TRUE;
    }
    if (!failed && elapsed >= score_duration) {
        if (loop_track[track]) {
            start_time = now;
            score_position = 0;
            start_pending = TRUE;
            trace("loop", track, 0);
        } else {
            stop_track();
        }
    }
}

static void cue(UINT family, BOOL ambient)
{
    char path[PATH_CAPACITY], name[12];
    struct Voice *voice;
    UINT clip, i, gain = ambient ? ambience_volume : sfx_volume;
    DWORD size, now = timeGetTime();
    struct Variants choices = variants[family];
    UINT cooldown = family == CUE_STEP || family == CUE_STEP_OUTDOOR ? 340 : 140;
    if (!gain || (last_clip[family] && now - last_time[family] < cooldown))
        return;
    clip = choices.first + random_below(choices.count);
    if (choices.count > 1 && clip == last_clip[family])
        clip = choices.first + (clip - choices.first + 1) % choices.count;

    voice = &voices[ambient ? AMBIENCE_VOICE : 0];
    if (!ambient) {
        for (i = 0; i < AMBIENCE_VOICE; ++i) {
            if (voices[i].file == INVALID_FILE) {
                voice = &voices[i];
                break;
            }
            if (now - voices[i].started > now - voice->started)
                voice = &voices[i];
        }
    }
    close_voice(voice);
    if (packed_bank) {
        UINT slot = BANK_MUSIC_COUNT + clip - 1;
        if (slot < BANK_ENTRY_COUNT)
            voice->file = open_bank_entry(slot);
        size = slot < BANK_ENTRY_COUNT ? bank_entries[slot].size : 0;
    } else {
        wsprintf(name, "W%02u.WAV", clip);
        path_for(path, name);
        voice->file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
        if (voice->file != INVALID_FILE && (_llseek(voice->file, 40, 0) != 40 ||
            _lread(voice->file, &size, sizeof(size)) != sizeof(size) || !size || (size & 1)))
            close_voice(voice);
    }
    if (voice->file == INVALID_FILE) {
        failed = TRUE;
        return;
    }
    voice->started = now;
    voice->remaining = size;
    voice->gain = (gain * 154U + 50) / 100;
    last_time[family] = now;
    last_clip[family] = clip;
    trace(ambient ? "ambience" : "effect", family, clip);
}

static void close_weather(void)
{
    if (weather_file != INVALID_FILE)
        _lclose(weather_file);
    weather_file = INVALID_FILE;
    weather_playing = DRY;
    weather_gain = 0;
}

/* Rain and wind go round without a seam and fade in and out. */
static void update_weather(void)
{
    if (weather_playing || !weather || !ambience_volume || !packed_bank)
        return;
    weather_slot = BANK_MUSIC_COUNT + variants[weather_cue[weather]].first - 1;
    weather_file = open_bank_entry(weather_slot);
    if (weather_file == INVALID_FILE)
        return;
    weather_remaining = bank_entries[weather_slot].size;
    weather_playing = weather;
    weather_gain = 0;
    trace("weather", weather, 0);
}

static BOOL mix_weather(UINT samples)
{
    UINT j, part, done = 0, goal = (ambience_volume * 154U + 50) / 100;
    UINT bytes = samples * sizeof(*input);
    LONG start = (LONG)bank_entries[weather_slot].offset;
    if (weather_playing != weather || ended)
        goal = 0;
    if (weather_gain < goal)
        ++weather_gain;
    else if (weather_gain > goal)
        --weather_gain;
    if (!weather_gain) {
        close_weather();
        return FALSE;
    }
    while (done < bytes) {
        part = weather_remaining > bytes - done ? bytes - done : (UINT)weather_remaining;
        if (_lread(weather_file, (char *)input + done, part) != part) {
            close_weather();
            return FALSE;
        }
        done += part;
        weather_remaining -= part;
        if (!weather_remaining) {
            if (_llseek(weather_file, start, 0) != start) {
                close_weather();
                return FALSE;
            }
            weather_remaining = bank_entries[weather_slot].size;
            trace("weather-loop", weather_playing, 0);
        }
    }
    for (j = 0; j < samples; ++j)
        mix[j] += ((long)input[j] * weather_gain) >> 8;
    return TRUE;
}

/* This runs on the game's own stack, which lies in the game's data segment. */
static BYTE FAR *mod_bytes(void)
{
    UINT here;
    return mod_state ? (BYTE FAR *)MAKELP(SELECTOROF((LPVOID)&here), mod_state) : NULL;
}

static void play_mod_sounds(void)
{
    BYTE FAR *mods = mod_bytes();
    UINT i, sound;
    weather = DRY;
    if (!mods)
        return;
    for (i = 0; i < MOD_SLOTS; ++i) {
        sound = mods[i];
        mods[i] = 0;
        if (!sound || sound >= sizeof(mod_cue) || ended)
            continue;
        if (mod_cue[sound] == CUE_BOW_SHOT) {
            arrow_flies = TRUE;
            arrow_time = timeGetTime();
        } else if (mod_cue[sound] == CUE_BOW_MISS || mod_cue[sound] == CUE_BOW_HIT) {
            landing = mod_cue[sound];
            continue;
        }
        cue(mod_cue[sound], FALSE);
    }
    if (landing)
        arrow_flies = FALSE;
    if (!ended && !watch_title && mods[MOD_SLOTS] < sizeof(weather_cue))
        weather = mods[MOD_SLOTS];
}

/* An arrow is heard to land a moment after it was shot; every other blow at once. */
static void blow(UINT plain, UINT arrow)
{
    if (arrow_flies && timeGetTime() - arrow_time < 1500)
        landing = arrow;
    else
        cue(plain, FALSE);
    arrow_flies = FALSE;
}

static int read_music_buffer(void)
{
    UINT prefix, needed, read_bytes, j;
    LONG start = (LONG)(music_offset + loop_start[track]);
    DWORD size = music_size - loop_start[track];
    prefix = music_remaining < sizeof(input) ? (UINT)music_remaining : sizeof(input);
    if (prefix && _lread(music_file, input, prefix) != prefix)
        return -1;
    music_remaining -= prefix;
    if (prefix == sizeof(input) || !loop_track[track])
        return prefix / sizeof(*input);
    if (_llseek(music_file, start, 0) != start)
        return -1;
    needed = sizeof(input) - prefix;
    read_bytes = size < needed ? (UINT)size : needed;
    if (_lread(music_file, (char *)input + prefix, read_bytes) != read_bytes)
        return -1;
    if (read_bytes < needed) {
        /* Repeat a clip shorter than a buffer in memory instead of seeking for every wrap. */
        for (j = (prefix + read_bytes) / 2; j < MUSIC_SAMPLES; ++j)
            input[j] = input[j - read_bytes / 2];
        read_bytes = (needed - 1) % read_bytes + 1;
        if (_llseek(music_file, start + read_bytes, 0) != start + read_bytes)
            return -1;
    }
    music_remaining = size - read_bytes;
    trace("music-loop", track, 0);
    return MUSIC_SAMPLES;
}

static void fill_wave(void)
{
    UINT i, j, slot, samples, bytes, voice_bytes, mixed_samples = 0;
    int music_samples = 0;
    BOOL music_ended = FALSE;
    struct Voice *voice;
    for (slot = 0; slot < BUFFER_COUNT; ++slot)
        if (!(output[slot].dwFlags & WHDR_INQUEUE))
            break;
    if (slot == BUFFER_COUNT)
        return;
    memset(mix, 0, SAMPLES * sizeof(*mix));
    if (music_file != INVALID_FILE) {
        music_samples = read_music_buffer();
        if (music_samples > 0) {
            UINT gain = (music_volume * 256U + 50) / 100;
            for (j = 0; j < (UINT)music_samples; ++j)
                mix[j] = ((long)input[j] * gain) >> 8;
            mixed_samples = (UINT)music_samples;
            if (!loop_track[track] && !music_remaining) {
                music_ended = TRUE;
                close_music_stream();
                memset(mix + mixed_samples, 0, (MUSIC_SAMPLES - mixed_samples) * sizeof(*mix));
            }
        } else {
            trace("music-wav-fallback", track, 0);
            stop_wave_music();
            load_midi_track();
            if (failed)
                return;
        }
    }
    voice_bytes = (mixed_samples ? MUSIC_SAMPLES : SAMPLES) * sizeof(*input);
    for (i = 0; i < VOICE_COUNT; ++i) {
        voice = &voices[i];
        if (voice->file == INVALID_FILE)
            continue;
        bytes = voice->remaining > voice_bytes ? voice_bytes : (UINT)voice->remaining;
        if (_lread(voice->file, input, bytes) != bytes) {
            failed = TRUE;
            return;
        }
        samples = bytes / sizeof(*input);
        if (samples > mixed_samples)
            mixed_samples = samples;
        for (j = 0; j < samples; ++j)
            mix[j] += ((long)input[j] * voice->gain) >> 8;
        voice->remaining -= bytes;
        if (!voice->remaining)
            close_voice(voice);
    }
    if (weather_playing && mix_weather(voice_bytes / sizeof(*input)))
        mixed_samples = voice_bytes / sizeof(*input);
    if (!mixed_samples)
        return;
    for (j = 0; j < mixed_samples; ++j) {
        long value = mix[j];
        pcm[slot][j] = value > 32767L ? 32767 : value < -32768L ? -32768 : (short)value;
    }
    output[slot].dwBufferLength = mixed_samples * sizeof(short);
    output_music[slot] = music_samples > 0;
    if (waveOutWrite(wave, &output[slot], sizeof(output[slot])))
        failed = TRUE;
    else if (music_ended)
        trace("music-end", track, (UINT)music_samples);
    if (recording)
        trace("pcm", mixed_samples, failed);
}

static void change_map(UINT destination, BOOL loading)
{
    if (destination == map && !loading && !ended)
        return;
    map = destination;
    boss = TRACK_NONE;
    story = TRACK_NONE;
    ended = FALSE;
    if (loading)
        defeated = 0;
    area = AREA_OUTDOOR;
    area_track = TRACK_NONE;
#if CHAPTER == 1
    if (map == 0 || map == 7) {
        area = AREA_TOWN;
        area_track = map == 0 ? TRACK_HAMLET : TRACK_BJARNARHAVEN;
    } else if ((map >= 2 && map <= 6) || (map >= 9 && map <= 20)) {
        area = AREA_DUNGEON;
        if (dungeon_music)
            area_track = map <= 6 ? TRACK_OPTIONAL_MINE : TRACK_OPTIONAL_FORTRESS;
    }
#else
    if (map == 0) {
        area = AREA_TOWN;
        area_track = TRACK_CROSSROADS;
    } else if (map >= 2 && map <= 27) {
        area = AREA_DUNGEON;
        if (dungeon_music)
            area_track = TRACK_OPTIONAL_CASTLE;
    }
#endif
    clear_voices(area_track == track);
    change_track(area_track);
    next_ambience = timeGetTime() + 3000;
}

static UINT boss_track(UINT species)
{
#if CHAPTER == 1
    return species == 0x4a && map == 20 ? TRACK_HRUNGNIR : TRACK_NONE;
#else
    static const BYTE kings[] = { TRACK_UTGARDHALOK, TRACK_RUNGNIR, TRACK_THRYM, TRACK_THIASSA };
    if (species == 0x83 && map == 27)
        return TRACK_SURTUR;
    if (species >= 0x84 && species <= 0x87 && map == 18 + (species - 0x84) * 2)
        return kings[species - 0x84];
    return TRACK_NONE;
#endif
}

static void audio_event(UINT event, UINT detail)
{
    UINT requested;
    trace("event", event, detail);
    if (event == TITLE)
        mod_state = detail;
    play_mod_sounds();
    switch (event) {
    case TITLE:
        area = AREA_SILENT;
        map = 0xffff;
        boss = TRACK_NONE;
        story = TRACK_NONE;
        defeated = 0;
        ended = FALSE;
        clear_voices(track == TRACK_TITLE);
        watch_title = TRUE;
        break;
    case SCENE:
    case LOAD:
        watch_title = FALSE;
        if (track == TRACK_TITLE)
            trace("title-screen", 0, 0);
        change_map(detail, event == LOAD);
        break;
    case SPELL:
        if (!ended && detail < sizeof(spell_cue))
            cue(spell_cue[detail], FALSE);
        break;
    case STEP:
        if (!ended && footsteps)
            cue(area == AREA_DUNGEON ? CUE_STEP : CUE_STEP_OUTDOOR, FALSE);
        break;
    case ACTION:
        if (!ended && detail > 0 && detail < sizeof(action_cue))
            cue(action_cue[detail], FALSE);
        break;
    case WEAPON_STRIKE:
        if (!ended && detail < sizeof(weapon_cue) && !(arrow_flies && timeGetTime() - arrow_time < 1500))
            cue(weapon_cue[detail], FALSE);
        break;
    case CREATURE_STRIKE:
        if (!ended && detail < sizeof(creature_cue) && creature_cue[detail])
            cue(creature_cue[detail], FALSE);
        break;
    case STORY:
        if (ended || boss)
            break;
        if (detail == 1 || detail == 2) {
            story = detail == 1 ? TRACK_STORY_LOSS : TRACK_STORY_SHADE;
            change_track(story);
        } else if (!detail && story) {
            story = TRACK_NONE;
            change_track(area_track);
        }
        break;
    case COMBAT:
        if (ended)
            break;
        if (detail == 0x233 || detail == 0x254 || detail == 0x255)
            cue(CUE_TRAP, FALSE);
        else if (detail == 0x33e || detail == 0x33f)
            cue(CUE_DOOR, FALSE);
        else if (detail == 0x205)
            cue(CUE_CAST_FAIL, FALSE);
        else if (detail == 0x224 || detail == 0x22e)
            cue(CUE_ACID, FALSE);
        else if (detail == 0x401 || detail == 0x3f7)
            cue(CUE_LOCK, FALSE);
        else if (detail == 0x1d1 || detail == 0x1d2 || detail == 0x1d5)
            cue(CUE_ERROR, FALSE);
        else if (detail == 0x1d)
            cue(CUE_MONSTER_DEATH, FALSE);
        else if (detail >= 0x81 && detail <= 0x83)
            cue(CUE_ARMOR, FALSE);
        else if (detail == 0x1b || detail == 0x1f || detail == 0x7f || detail == 0x80 || detail == 0xd5)
            blow(CUE_MISS, CUE_BOW_MISS);
        else if (detail != 0x1a && detail != 0xd3)
            blow(CUE_HIT, CUE_BOW_HIT);
        break;
    case BOSS_ENGAGED:
        requested = boss_track(detail);
        if (!ended && !boss && requested && !(defeated & (1 << (requested - TRACK_HRUNGNIR)))) {
            story = TRACK_NONE;
            boss = requested;
            change_track(boss);
        }
        break;
    case BOSS_DEFEATED:
        requested = boss_track(detail);
        if (requested && requested == boss) {
            defeated |= 1 << (requested - TRACK_HRUNGNIR);
            boss = TRACK_NONE;
            change_track(area_track);
            cue(requested == TRACK_HRUNGNIR || requested == TRACK_SURTUR ?
                CUE_FINAL_VICTORY : CUE_BOSS_VICTORY, FALSE);
        }
        break;
    case PLAYER_DEATH:
    case ENDING:
        boss = TRACK_NONE;
        story = TRACK_NONE;
        ended = TRUE;
        requested = event == ENDING ? TRACK_ENDING : TRACK_DEATH;
        clear_voices(track == requested);
        change_track(requested);
        if (event == PLAYER_DEATH)
            cue(CUE_DEATH, FALSE);
        break;
    }
}

static void timer_tick(void)
{
    DWORD now;
    update_title();
    now = timeGetTime();
    if (!ended && !boss && !story && area >= AREA_OUTDOOR && (long)(now - next_ambience) >= 0) {
        BYTE FAR *mods = mod_bytes();
        UINT family = CUE_OUTDOOR_AIR, daytime = mods ? mods[MOD_SLOTS + 1] : DAY;
        if (area == AREA_OUTDOOR && !weather) {
            if (daytime == NIGHT)
                family = random_below(4) ? CUE_NIGHT_CRICKETS : CUE_NIGHT_OWL;
            else if (daytime == DAWN)
                family = CUE_MORNING_BIRDS;
        }
        if (area == AREA_DUNGEON) {
#if CHAPTER == 1
            family = map <= 6 ? CUE_MINE_AIR : CUE_FORTRESS_AIR;
#else
            family = CUE_CASTLE_AIR;
#endif
            if (random_below(2))
                family = CUE_DRIP;
        }
        cue(family, TRUE);
        next_ambience = now + 9000 + random_below(13000);
    }
    play_mod_sounds();
    if (landing && now - arrow_time >= 250) {
        cue(landing, FALSE);
        landing = CUE_NONE;
    }
    update_weather();
    play_midi(now);
    fill_wave();
    if (music_file != INVALID_FILE && !failed)
        fill_wave();
}

LRESULT FAR PASCAL __export AudioWindow(HWND window, UINT message, WPARAM word, LPARAM data)
{
    if (message == AUDIO_MESSAGE || message == WM_TIMER || message == MM_WOM_DONE) {
        if (message == AUDIO_MESSAGE)
            audio_event(word, LOWORD(data));
        else if (message == WM_TIMER)
            timer_tick();
        else {
            if (track == TRACK_TITLE)
                update_title();
            if (music_file != INVALID_FILE)
                fill_wave();
        }
        if (failed) {
            trace("fallback", word, LOWORD(data));
            close_audio();
        }
        return 0;
    }
    return DefWindowProc(window, message, word, data);
}

static UINT volume(LPCSTR key, int fallback, LPCSTR settings)
{
    UINT result = GetPrivateProfileInt("Audio", key, fallback, settings);
    return result <= 100 ? result : fallback;
}

static UINT preferred_midi_device(void)
{
    MIDIOUTCAPS caps;
    UINT device, count = midiOutGetNumDevs();
    for (device = 0; device < count; ++device) {
        if (!midiOutGetDevCaps(device, &caps, sizeof(caps)) && caps.wTechnology == MOD_FMSYNTH)
            return device;
    }
    return MIDI_MAPPER;
}

int FAR PASCAL LibMain(HINSTANCE module, WORD data_segment, WORD heap_size, LPSTR command)
{
    char *separator;
    char path[PATH_CAPACITY];
    HFILE marker;
    static WNDCLASS type;
    PCMWAVEFORMAT format;
    UINT i, midi_device, result;

    (void)data_segment;
    (void)heap_size;
    (void)command;
    instance = module;
    for (i = 0; i < VOICE_COUNT; ++i)
        voices[i].file = INVALID_FILE;
    if (!GetModuleFileName(instance, assets, sizeof(assets)))
        return 0;
    separator = strrchr(assets, '\\');
    if (!separator || separator - assets > sizeof(assets) - 24)
        return 0;
    lstrcpy(separator + 1, "AUDIOMOD\\");
    path_for(path, "AUDIOQA.ON");
    marker = _lopen(path, OF_READ);
    if (marker != INVALID_FILE) {
        _lclose(marker);
        recording = TRUE;
    }
    path_for(path, "AUDIO.INI");
    if (!GetPrivateProfileInt("Audio", "Enabled", 1, path))
        return 0;
    music_volume = volume("Music", 42, path);
    sfx_volume = volume("Effects", 70, path);
    ambience_volume = volume("Ambience", 20, path);
    dungeon_music = GetPrivateProfileInt("Audio", "DungeonMusic", 0, path) != 0;
    footsteps = GetPrivateProfileInt("Audio", "Footsteps", 0, path) != 0;
    midi_device = GetPrivateProfileInt("Audio", "MidiDevice", -2, path);
    random_state = timeGetTime();
    path_for(path, "WAVONLY.ON");
    marker = _lopen(path, OF_READ);
    if (marker != INVALID_FILE) {
        _lclose(marker);
        trace("audio-wav-only", CHAPTER, 0);
        if (!load_audio_bank())
            return 0;
    } else {
        if (midi_device == MIDI_AUTO)
            midi_device = preferred_midi_device();
        result = midiOutOpen(&midi, midi_device, 0, 0, CALLBACK_NULL);
        if (result && midi_device == (UINT)MIDI_MAPPER && midiOutGetNumDevs())
            result = midiOutOpen(&midi, 0, 0, 0, CALLBACK_NULL);
        trace("midi-output", midi_device, 0);
        trace("midi-device", result, midiOutGetNumDevs());
        if (result)
            return 0;
    }

    memset(&type, 0, sizeof(type));
    type.lpfnWndProc = AudioWindow;
    type.hInstance = instance;
    type.lpszClassName = relay_class;
    relay_registered = RegisterClass(&type) != 0;
    if (relay_registered)
        relay = CreateWindow(relay_class, "", WS_POPUP, 0, 0, 0, 0,
                             NULL, NULL, instance, NULL);
    if (!relay) {
        close_audio();
        return 0;
    }
    player_task = GetWindowTask(relay);

    format.wf.wFormatTag = WAVE_FORMAT_PCM;
    format.wf.nChannels = 1;
    format.wf.nSamplesPerSec = RATE;
    format.wf.nAvgBytesPerSec = RATE * 2L;
    format.wf.nBlockAlign = 2;
    format.wBitsPerSample = 16;
    result = waveOutOpen(&wave, WAVE_MAPPER, &format.wf, (DWORD)relay, 0, CALLBACK_WINDOW);
    if (result)
        result = waveOutOpen(&wave, WAVE_MAPPER, &format.wf, 0, 0, CALLBACK_NULL);
    trace("wave-device", result, waveOutGetNumDevs());
    if (!result) {
        for (i = 0; i < BUFFER_COUNT; ++i) {
            output[i].lpData = (LPSTR)pcm[i];
            output[i].dwBufferLength = sizeof(pcm[i]);
            if (waveOutPrepareHeader(wave, &output[i], sizeof(output[i])))
                break;
            ++prepared_buffers;
        }
        if (prepared_buffers == BUFFER_COUNT && SetTimer(relay, 1, 30, NULL)) {
            trace("ready", CHAPTER, 0);
            return 1;
        }
    }
    close_audio();
    return 0;
}

int FAR PASCAL __export WEP(int reason)
{
    (void)reason;
    close_audio();
    trace("closed", CHAPTER, 0);
    return 1;
}
