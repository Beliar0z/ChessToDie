shader_type canvas_item;

// Subtle cinematic vignette (~28% corner darkening, keeps screen center untouched)
uniform float vignette_strength : hint_range(0.0, 0.8) = 0.28;
uniform float inner_radius : hint_range(0.1, 0.9) = 0.48;
uniform float outer_radius : hint_range(0.4, 1.5) = 1.05;
uniform vec4 vignette_color : source_color = vec4(0.02, 0.014, 0.022, 1.0);

void fragment() {
	vec2 centered = (UV - vec2(0.5)) * vec2(1.28, 1.0);
	float dist = length(centered);
	float vig = smoothstep(inner_radius, outer_radius, dist);
	COLOR = vec4(vignette_color.rgb, vig * vignette_strength);
}
