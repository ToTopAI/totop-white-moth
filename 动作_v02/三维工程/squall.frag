#version 330 core
// Distance-limited integration of a humid midnight atmosphere in the same meter space as Cycles.
in vec2 uv;
uniform sampler2D depth;
uniform sampler3D cells;
uniform mat3 orient;
uniform vec3 origin;
uniform vec2 sensor;
uniform float sec;
uniform int samples;
out vec4 lightfield;

vec4 field(vec3 p) {return textureLod(cells,p*(1./96.),0.);}
float n3(vec3 p){return field(p).r;}
const mat3 spin=mat3(0.00,0.80,0.60,-0.80,0.36,-0.48,-0.60,-0.48,0.64);
float fractal(vec3 p) {
    float n=n3(p)*.475;
    p=spin*p*2.08;n+=n3(p)*.287;
    p=spin*p*2.18;n+=n3(p)*.158;
    p=spin*p*2.21;n+=n3(p)*.08;
    return n;
}
float sq(float x){return x*x;}
float puff(float x){return exp(-x*x);}
float cloudlet(vec3 q) {
    vec3 i=field(q*.54).gba-.5;
    i.z*=1.26;
    return fractal(q+i*1.13);
}
void main(){
    // Data origin is the top-left pixel. OpenGL simply maps the first texture row to the first output row.
    vec3 film=vec3((uv.x-.5)*sensor.x,(.5-uv.y)*sensor.y,-1.);
    vec3 ray=normalize(orient*film);
    vec2 hits=texture(depth,uv).rg;
    float hit=length(film)*hits.x;
    float mz=1600.*hits.y;
    if(mz<1599. && abs(hit-mz)<125.)hit=mix(hit,mz,.87);
    float edge=1.;
    #ifndef TRAIN
    if(sec>2.52&&sec<12.9&&ray.z>.13&&(hit<14.||mz<639.&&hit>632.)){
        edge=smoothstep(1.,684.,mz);
        hit=772.;
    }
    #else
    // A nearby tower should occlude the sky and the elevated haze for the entire traversal.
    if(mz>0.&&mz<654.)hit=min(hit,max(.13,mz));
    #endif
    hit=min(1700.,hit);
    float distanceScale=clamp(hit/933.,0.,1.);
    float alt=smoothstep(.0,.82,ray.z);
    float g=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    vec3 sum=vec3(0.);float trans=1.;
    if(hit>26.){
        float D=hit*.001;
        float haze=(.148+.064*puff((ray.z-.174)*4.))*(.99-.43*alt)*min(1.39,D);
        vec3 air=mix(vec3(.022,.043,.069),vec3(.039,.065,.091),smoothstep(-.5,.16,ray.z));
        sum+=air*haze;
        trans*=1.-haze;
        // A medium-height strand between the camera and the western forewing.
        float y0=268.,y1=min(hit*ray.y+origin.y,1120.);
        float stepY=(1120.-268.)/float(samples);
        float ds=stepY/max(.33,ray.y);
        float t=sec-16.;
        for(int i=0;i<256;i++){
            float y=y0+(float(i)+g)*stepY;
            if(y>y1||trans<.008||i>=samples) break;
            vec3 p=origin+ray*((y-origin.y)/max(.01,ray.y));
            float cloud=0.,tier=0.,bank=0.,low=0.,dust=0.;
            float headwind=t*7.48;
            vec3 q=p-vec3(headwind,t*1.09,t*.74);
            float flavor=0.;
            float west=puff((p.y-462.+.09*p.x)/54.);
            if (west>.001) {
                float start=201.-.298*(p.x+85.)+5.3*sin(p.x*.026+.11*t)+.74*t;
                float z1=(p.z-start)/(12.+.022*max(0.,-p.x));
                #ifdef TRAIN
                float horizontal=.71*puff((q.x+296.)/107.);
                #else
                float horizontal=puff((q.x+156.)/109.);
                #endif
                if(abs(z1)<3.8 && horizontal>.005){
                    vec3 r=q*vec3(.036,.028,.069);
                    vec4 fluff=field(r*.42);
                    z1+=(fluff.g-.5)*1.72+(n3(r*1.1)-.5)*.89;
                    float stream=cloudlet(r+fluff.rgb);
                    float s=west*horizontal*puff(z1);
                    flavor=smoothstep(.18,.83,stream+z1*.12);
                    cloud=smoothstep(.29,.71,stream+.125*s)*s*.0354;
                }
            }
            #ifndef TRAIN
            // Dark rain cells hang below the city-wide inversion. Their tips break off into a moving skein.
            if (p.y<732.&&p.z>76.&&p.z<450.) {
                float wind=t*5.32;
                vec3 u=p-vec3(wind,.32*wind,wind*.16);
                float bandY=puff((p.y-297.+.142*p.x)/46.);
                float ht=p.z-149.+.238*p.x+8.2*sin(2.12+.035*p.x+.061*t)+.071*(p.y-297.);
                float curl=fractal(u*vec3(.021,.032,.053));
                float v=ht+17.*(curl-.48);
                float a=bandY*puff(v/7.76)*puff((u.x+91.)/101.);
                float mist=puff((p.y-520.)/117.)*puff((p.z-225.+.094*p.x+.096*p.y-37.*sin(u.x*.0101))/42.)*puff((u.x+85.)/226.);
                float pattern=cloudlet(u*vec3(.018,.013,.029));
                float haze=smoothstep(.244,.816,.76*pattern+.24*curl);
                cloud+=a*.0227*haze;flavor+=.453*a;
                tier+=.00268*mist*haze;
            }
            #endif
            // A bank of cloud obscures the abdomen, but lies behind the grasping fingers.
            float skirt=puff((p.y-839.)/76.)*smoothstep(752.,794.,p.y);
            if(skirt>.001){
                float base=182.+.095*p.x+20.*sin(p.x*.017+.58)+13.*sin(.044*p.y+.006*p.x);
                float w=puff((p.z-base)/96.);
                if(w>.002){
                    float m=cloudlet(q*vec3(.012,.016,.029)+13.);
                    float b=skirt*w*(.42+.91*puff((p.x+61.)/102.));
                    bank=b*(.26+.74*smoothstep(.29,.671,m))*.0138;
                    bank+=skirt*puff((p.z-216.)/71.)*puff((p.x+74.)/132.)*.0062;
                }
            }
            // Bands of cooler vapor wrap around the towers, with a brighter and higher tongue to the east.
            float layer=puff((p.y-617.)/163.);
            if(layer>.005&&p.z>-130. &&p.z<370.){
                float bandZ=104.-.045*p.x+22.*sin(q.x*.013)+36.*cos(q.y*.031);
                float cloudshape=puff((p.z-bandZ)/63.);
                float ridge=puff((p.z-187.+sin(q.x*.025)*26.)/67.)*smoothstep(65.,355.,p.x);
                if (cloudshape+ridge>.003){
                    float m=cloudlet(q*vec3(.018,.017,.047)+3.7);
                    low=(.00217*cloudshape+.00133*ridge)*layer*smoothstep(.295,.813,m);
                    low+=.0046*layer*puff((p.x+191.)/92.)*puff((p.z-126.)/54.)*smoothstep(.198,.71,m);
                }
            }
            if(p.z>241.) {
                vec3 qh=p-vec3(t*10.4,-2.,t*.71);
                float veil=puff((p.y-595.)/298.)*puff((p.z-524.-97.*sin(p.x*.0068))/224.);
                if(veil>.01){
                    float m=fractal(qh*vec3(.007,.012,.018));
                    tier+=veil*smoothstep(.318,.725,m)*.000594;
                }
            }
            // Fine airborne scales below the west wing are advected down the same canyon.
            if(p.z<402. && p.z>-114. && p.x<-12. && y>291. && y<950.){
                float h=230.-p.z;
                float ctrX=-333.+h*.906+23.*sin(h*.026+.33*t);
                float ctrY=762.-h*1.82;
                float width=37.+.115*max(0.,h);
                float veil=puff((p.x-ctrX)/width)*puff((p.y-ctrY)/98.);
                float downwash=smoothstep(20.+max(h,0.)*.0142,21.91+max(h,0.)*.018,sec);
                float bound=smoothstep(-55.,37.,h)*(1.-smoothstep(230.,318.,h));
                if (veil>.001){
                    vec3 cellsPos=(p+vec3(-sec*6.4,0.,sec*12.8))*vec3(.034,.025,.026);
                    float v=cloudlet(cellsPos);
                    dust=smoothstep(.327,.69,v)*veil*bound*(.00228+.0053*downwash);
                }
            }
            // The advancing downwash forms a bright, tumbling sheet below the hindwing.
            if(sec>19.78 && p.z<328. && p.z>-6. && p.x<-8. && p.x>-534. && y>412. && y<971.){
                float a=sec-19.91;
                float path=242.+.093*(p.x+247.)+11.*sin(.039*p.x+.4);
                float fall=path-p.z;
                float age=a-max(0.,(.00153*(295.+p.x)));
                float life=smoothstep(.0,.79,age)*smoothstep(-38.,13.,fall)*(1.-smoothstep(12.+age*22.+age*age*4.2,45.+age*38.+age*age*5.,fall));
                float thick=puff((p.y-884.+1.25*fall+8.*a)/(77.+.12*fall));
                float spread=puff((p.x+307.-.492*fall-29.*sin(.043*fall)) / (100.+.15*fall));
                float section=thick*spread*life;
                if(section>.001){
                    vec3 v=vec3(p.x-.37*fall-11.*a,p.y+.81*fall,p.z+25.*a+1.82*a*a);
                    float stream=cloudlet(v*vec3(.056,.021,.013));
                    float detail=fractal(v*.072+2.);
                    float cycle=sec-.0108*max(fall,0.)+.00083*(p.x+120.);
                    float wave=.6*puff((cycle-20.12)/.345)+puff((cycle-21.24)/.329)
                             +.93*puff((cycle-22.385)/.341)+1.07*puff((cycle-23.37)/.318);
                    dust+=section*smoothstep(.264,.814,.786*stream+.357*detail)*(.00461+.00526*wave);
                }
            }
            // A broken layer of warm, light-polluted air at rooftop height.
            if (p.z<87. && p.z>-144. && p.y<742.) {
                float canyon=puff((p.y-453.)/181.)*puff((p.z-7.+.088*p.x+18.*sin(p.y*.021))/45.);
                if (canyon>.005) {
                    float streak=cloudlet(q*vec3(.029,.015,.036));
                    low+=canyon*(.00028+.00128*smoothstep(.249,.773,streak));
                }
            }
            vec3 yellow=vec3(.092,.065,.038)*puff((p.x-19.)/181.)*puff((p.z-117.)/62.);
            vec3 mainCol=mix(vec3(.045,.069,.093),vec3(.215,.27,.318),min(1.,flavor));
            vec3 bankCol=vec3(.034,.061,.082)+yellow*.37;
            vec3 lowCol=vec3(.057,.083,.112)+yellow*.47;
            lowCol+=vec3(.072,.03,.004)*puff((p.x-54.)/122.)*puff((p.z+34.)/71.);
            vec3 veilCol=vec3(.049,.081,.118);
            float total=cloud+bank+low+tier+dust;
            if (total>1.e-7){
                float att=exp(-ds*total);
                sum+=trans*(1.-att)*(cloud*mainCol+bank*bankCol+low*lowCol+tier*veilCol+dust*vec3(.263,.323,.378))/total;
                trans*=att;
            }
        }
        if (hit>1110.){
            float k=clamp((hit-1110.)/470.,0.,1.);
            float m=fractal((origin+ray*1172.-vec3(sec*7.2,2.,0.))*vec3(.0051,.0085,.013));
            float fog=k*(.13+.45*m)*(.347+.56*puff((ray.z-.33)/.31));
            sum+=trans*fog*mix(vec3(.039,.064,.097),vec3(.006,.017,.028),smoothstep(.24,.72,ray.z));
            trans*=1.-fog;
        }
    }
    lightfield=mix(vec4(.0,.0,.0,1.),vec4(sum,trans),edge);
}
