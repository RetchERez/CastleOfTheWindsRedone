#include <windows.h>
#include <mmsystem.h>
#include <string.h>

#define AUDIO_MESSAGE 0x8477
#define RATE 22050
#define SAMPLES 1536
#define BUFFER_COUNT 2
#define VOICE_COUNT 4
#define AMBIENCE_VOICE (VOICE_COUNT - 1)
#define PATH_CAPACITY 260
#define INVALID_FILE ((HFILE)-1)
#define MIDI_AUTO ((UINT)-2)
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
struct MidiEvent { DWORD time, message; };
struct Voice { HFILE file; DWORD remaining, started; UINT gain; };

static const char relay_class[] = "CotwAudioRedone" STRINGIFY(CHAPTER);
static const BYTE spell_cue[] = {
    CUE_HEAL, CUE_DETECT, CUE_DETECT, CUE_ARCANE, CUE_TELEPORT, CUE_SHIELD,
    CUE_DETECT, CUE_ICE, CUE_DETECT, CUE_DETECT, CUE_IDENTIFY, CUE_ARCANE,
    CUE_HEAL, CUE_ICE, CUE_HEAL, CUE_FIRE, CUE_LIGHTNING, CUE_CURSE,
    CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SHIELD, CUE_SLEEP,
    CUE_SLOW, CUE_TELEPORT, CUE_TELEPORT, CUE_HEAL, CUE_FIRE, CUE_LIGHTNING,
    CUE_HEAL, CUE_TRANSFORM, CUE_TRAP, CUE_ARCANE, CUE_TELEPORT, CUE_SUMMON
};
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
static UINT prepared_buffers;
static struct Voice voices[VOICE_COUNT];
static WAVEHDR output[BUFFER_COUNT];
static short pcm[BUFFER_COUNT][SAMPLES], input[SAMPLES];
static long mix[SAMPLES];
static char assets[PATH_CAPACITY];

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

static void clear_voices(void)
{
    UINT i;
    for (i = 0; i < VOICE_COUNT; ++i)
        close_voice(&voices[i]);
    if (wave && waveOutReset(wave))
        failed = TRUE;
}

static void stop_track(void)
{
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
    if (relay) {
        KillTimer(relay, 1);
        DestroyWindow(relay);
        relay = NULL;
    }
    if (relay_registered) {
        UnregisterClass(relay_class, instance);
        relay_registered = FALSE;
    }
    clear_voices();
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
}

static void change_track(UINT requested)
{
    char name[12], path[PATH_CAPACITY];
    HFILE file;
    UINT bytes;
    if (requested == track)
        return;
    trace("track", requested, track);
    stop_track();
    track = requested;
    if (!track || !music_volume)
        return;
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
    wsprintf(name, "W%02u.WAV", clip);
    path_for(path, name);
    voice->file = _lopen(path, OF_READ | OF_SHARE_DENY_NONE);
    if (voice->file == INVALID_FILE || _llseek(voice->file, 40, 0) != 40 ||
        _lread(voice->file, &size, sizeof(size)) != sizeof(size) || !size || (size & 1)) {
        close_voice(voice);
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

static void fill_wave(void)
{
    UINT i, j, slot, samples, bytes, mixed_samples = 0;
    struct Voice *voice;
    for (slot = 0; slot < BUFFER_COUNT; ++slot)
        if (!(output[slot].dwFlags & WHDR_INQUEUE))
            break;
    if (slot == BUFFER_COUNT)
        return;
    memset(mix, 0, sizeof(mix));
    for (i = 0; i < VOICE_COUNT; ++i) {
        voice = &voices[i];
        if (voice->file == INVALID_FILE)
            continue;
        bytes = voice->remaining > sizeof(input) ? sizeof(input) : (UINT)voice->remaining;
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
    if (!mixed_samples)
        return;
    for (j = 0; j < mixed_samples; ++j) {
        long value = mix[j];
        pcm[slot][j] = value > 32767L ? 32767 : value < -32768L ? -32768 : (short)value;
    }
    output[slot].dwBufferLength = mixed_samples * sizeof(short);
    if (waveOutWrite(wave, &output[slot], sizeof(output[slot])))
        failed = TRUE;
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
    clear_voices();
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
    switch (event) {
    case TITLE:
        area = AREA_SILENT;
        map = 0xffff;
        boss = TRACK_NONE;
        story = TRACK_NONE;
        defeated = 0;
        ended = FALSE;
        clear_voices();
        change_track(TRACK_TITLE);
        break;
    case SCENE:
    case LOAD:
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
        if (!ended && detail < sizeof(weapon_cue))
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
            cue(CUE_MISS, FALSE);
        else if (detail != 0x1a && detail != 0xd3)
            cue(CUE_HIT, FALSE);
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
        clear_voices();
        change_track(event == ENDING ? TRACK_ENDING : TRACK_DEATH);
        if (event == PLAYER_DEATH)
            cue(CUE_DEATH, FALSE);
        break;
    }
}

static void timer_tick(void)
{
    DWORD now = timeGetTime();
    if (!ended && !boss && !story && area >= AREA_OUTDOOR && (long)(now - next_ambience) >= 0) {
        UINT family = CUE_OUTDOOR_AIR;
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
    play_midi(now);
    fill_wave();
}

LRESULT FAR PASCAL __export AudioWindow(HWND window, UINT message, WPARAM word, LPARAM data)
{
    if (message == AUDIO_MESSAGE || message == WM_TIMER) {
        if (message == AUDIO_MESSAGE)
            audio_event(word, LOWORD(data));
        else
            timer_tick();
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
    if (midi_device == MIDI_AUTO)
        midi_device = preferred_midi_device();
    random_state = timeGetTime();
    result = midiOutOpen(&midi, midi_device, 0, 0, CALLBACK_NULL);
    if (result && midi_device == (UINT)MIDI_MAPPER && midiOutGetNumDevs())
        result = midiOutOpen(&midi, 0, 0, 0, CALLBACK_NULL);
    trace("midi-output", midi_device, 0);
    trace("midi-device", result, midiOutGetNumDevs());
    if (result)
        return 0;

    format.wf.wFormatTag = WAVE_FORMAT_PCM;
    format.wf.nChannels = 1;
    format.wf.nSamplesPerSec = RATE;
    format.wf.nAvgBytesPerSec = RATE * 2L;
    format.wf.nBlockAlign = 2;
    format.wBitsPerSample = 16;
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
        if (prepared_buffers == BUFFER_COUNT) {
            memset(&type, 0, sizeof(type));
            type.lpfnWndProc = AudioWindow;
            type.hInstance = instance;
            type.lpszClassName = relay_class;
            relay_registered = RegisterClass(&type) != 0;
            if (relay_registered)
                relay = CreateWindow(relay_class, "", WS_POPUP, 0, 0, 0, 0,
                                     NULL, NULL, instance, NULL);
            if (relay && SetTimer(relay, 1, 30, NULL)) {
                trace("ready", CHAPTER, 0);
                return 1;
            }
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
