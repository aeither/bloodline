#version 330
in vec3 local;
flat in vec3 hue;
flat in float heat;
flat in float seed;
in float depth;
uniform bool crimson;
out vec4 color;
void main(){
    vec3 n=abs(normalize(cross(dFdx(local),dFdy(local))));
    float x=local.x+local.z;
    float floorNo=local.y*(10.+mod(seed,21.));
    float window=step(.49,fract(sin(dot(vec2(floor(x*5.),floor(floorNo)),vec2(23.3,112.3))+seed)*443.4));
    float pane=step(.30,fract(floorNo))*step(.28,fract(x*5.));
    vec3 c=hue*(.14+.24*n.x+.39*local.y+.44*window*pane);
    if(n.y>.5){
        float rim=step(.425,max(abs(local.x),abs(local.z)));
        c=hue*(.84+.3*rim)+.13;
    }
    if(crimson){
        float edge=step(.453,max(abs(local.x),abs(local.z)));
        c=hue*(.10+.23*n.x+.34*local.y+.58*window*pane);
        if(n.y>.5) c=hue*(.48+.65*edge)+vec3(.11,.055,.04)*edge;
        c+=vec3(.19,.035,.025)*window*pane*local.y;
        c=mix(c,vec3(1.,.94,.88),sqrt(heat));
        c=mix(c,vec3(.12,.004,.014),clamp(.05-depth*.48,0.,.48));
    }else{
    c=mix(c,vec3(1.,.51,.18)+.45*local.y,heat);
    c=mix(c,vec3(.035,.075,.15),clamp(.12-depth*.65,0.,.58));
    }
    color=vec4(c,1.);
}
