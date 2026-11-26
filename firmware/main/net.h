#pragma once

// Called from the network task whenever the server's mood changes (0 happy .. 3 furious).
typedef void (*net_mood_cb_t)(int mood);

// Called from the network task when the server asks for a clip (its id, e.g. "yell1").
typedef void (*net_say_cb_t)(const char *clip);

// Join WiFi (credentials in secrets.h) and poll ANGER_URL twice a second.
void net_start(net_mood_cb_t on_mood, net_say_cb_t on_say);
