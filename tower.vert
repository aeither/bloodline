#version 330
in vec3 corner;
in vec2 lot;
in vec2 state;
in vec3 tint;
uniform vec3 camera; // azimuth, elevation, view width
uniform vec2 focus;
out vec3 local;
flat out vec3 hue;
flat out float heat;
flat out float seed;
out float depth;
void main(){
    float a=camera.x, e=camera.y;
    vec2 front=vec2(sin(a),cos(a));
    vec2 side=vec2(cos(a),-sin(a));
    local=corner;
    seed=float(gl_InstanceID);
    hue=tint;
    heat=state.y;
    float width=.78+.12*fract(seed*.382);
    vec2 p=lot-focus+corner.xz*width;
    float h=corner.y*state.x;
    float z=dot(p,front);
    depth=(z*cos(e)+h*sin(e))/camera.z;
    vec2 xy=vec2(dot(p,side),h*cos(e)-z*sin(e));
    float w=1.-depth*.36;
    gl_Position=vec4(2.*xy/camera.z,-depth*.55,w);
    if(state.x<.025) gl_Position=vec4(2.,2.,2.,1.);
}
