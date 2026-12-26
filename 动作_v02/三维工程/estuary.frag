#version 330 core
// World-space participating media along the actual C camera rays. Distance units are meters.
in vec2 uv;
uniform sampler2D depth;
uniform sampler2D bufferLight;
uniform sampler3D cells;
uniform mat3 orient;
uniform vec3 origin;
uniform vec2 sensor;
uniform float sec;
uniform int samples;
out vec4 lightfield;
vec4 field(vec3 p){return textureLod(cells,p/96.,0.);}
float puff(float r){return exp(-r*r);}
const mat3 spin=mat3(0.,.8,.6,-.8,.36,-.48,-.6,-.48,.64);
float fbm(vec3 q){
    q+=.98*(field(q*.44).gba-.5);
    float x=.479*field(q).r;
    q=spin*q*2.03;x+=.286*field(q).r;
    q=spin*q*2.19;x+=.157*field(q).r;
    q=spin*q*2.31;x+=.078*field(q).r;
    return x;
}
vec2 trail(vec3 p,float time,float wing){
    float a=time-12.627-(wing>0.?.391:.0);
    if(a<=.0)return vec2(0.);
    float y0=786.+wing*81.;
    float x0=113.+wing*190.;
    // Two separate rotating wakes. The seam lifts with the moth; the denser portion
    // sinks down the glazed sides of the two towers and slowly loses coherence.
    float sheet=clamp((p.z-125.)/367.,-.6,1.86);
    float down=149.-p.z;
    float age=a-clamp(.0031*down,-.12,.47);
    float zcenter=285.-27.*a;
    float spread=55.+13.2*a;
    float z=p.z-zcenter;
    float offset=31.*sin(p.z*.012-.42*a+wing*2.63)+11.*cos(p.z*.037-.408*a+wing)+
                   131.*(field(vec3(p.z*.008+p.y*.004,11.9+wing,a*.1)).b-.5);
    float arc=wing*(69.+.204*z+offset);
    float x=p.x-x0-arc+11.*a;
    float y=p.y-y0+9.5*a+52.*cos(.013*p.z-.566*a);
    float w=puff(x/spread)*puff(y/(spread+49.))*puff(z/(139.+13.*a));
    float gust=smoothstep(.0,1.91,age)*(1.-smoothstep(4.1,11.6,age));
    float vane=0.;
    if(w*gust>.001){
        vec3 q=vec3(x-17.*a,p.y+10.*a,p.z+27.9*a);
        float k=fbm(q*vec3(.026,.017,.014));
        vane=w*gust*smoothstep(.283,.709,k);
    }
    float lift=0.;
    if(a<5.93&&p.z>265.){
        float r=(p.z-305.)/419.;
        float tower=puff((p.x-x0+36.*r-wing*83.*r-23.*sin(p.z*.015+a))/74.)*puff((p.y-y0+117.*r)/108.);
        float cutoff=1.-smoothstep(.41,.92,r-.156*a);
        if(tower*cutoff>.001){
            float f=fbm((p+vec3(-7.*a,11.*a,-41.*a))*vec3(.018,.016,.012));
            lift=gust*smoothstep(276.,463.,p.z)*tower*cutoff*(1.-smoothstep(1.5,5.76,a))*smoothstep(.293,.74,f);
        }
    }
    return vec2(vane,lift);
}
void main(){
    vec3 film=vec3((uv.x-.5)*sensor.x,(.5-uv.y)*sensor.y,-1.);
    vec3 ray=normalize(orient*film);
    vec2 dm=texture(depth,uv).rg;
    float hit=dm.x*length(film),m=4100.*dm.y;
    if(m<4099.&&abs(hit-m)<296.)hit=mix(hit,m,.85);
    hit=clamp(hit,.0,3750.);
    float rnd=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    float alt=smoothstep(-.02,.74,ray.z);
    vec3 sum=vec3(0.);
    float trans=1.;
    if(hit>110.){
        float base=(.106+.059*puff((ray.z-.092)*5.2))*(1.-.55*alt)*min(1.59,hit*.000508);
        vec3 hue=mix(vec3(.029,.052,.081),vec3(.009,.027,.058),alt);
        sum+=base*hue;
        trans*=1.-base;
    }
    if(hit>628.){
        float stepv=2720./float(samples);
        float t=sec-4.;
        for(int i=0;i<251;i++){
            float d=624.+(float(i)+rnd)*stepv;
            if(i>=samples||d>hit||trans<.005)break;
            vec3 p=origin+d*ray;
            float fog=0.,glow=0.,cirrus=0.,stratus=0.,fall=0.,dust=0.;
            float phase=0.;
            if(p.z<402.){
                // Two shallow layers over the river and urban streetlight glow.
                float h=p.z+71.+23.*sin(p.x*.007+.21*t)+21.*cos(.012*p.y-.009*p.x);
                float sea=puff((p.y+124.)/329.)*puff(h/53.);
                float low=puff((p.y-676.)/622.)*puff((p.z-94.+37.*sin(p.x*.006+.24*t)+22.*cos(p.y*.019))/101.);
                float far=puff((p.y-1371.)/546.)*puff((p.z-146.)/169.);
                if(sea+low+far>.004){
                    vec3 v=p-vec3(8.44*t,1.81*t,.5*t);
                    float b=fbm(v*vec3(.011,.013,.029));
                    float a=smoothstep(.284,.72,b);
                    glow=sea*(.051+.74*a)*.000447;
                    fog=low*(.116+.818*a)*.000786+far*(.28+.69*a)*.000812;
                    phase=b;
                }
            }
            if(p.z>128.){
                // Feathery strata occluding the wingtips and sweeping in front of the feet.
                float y=puff((p.y-432.)/125.);
                float z=p.z-232.+.133*p.x+33.*sin(p.x*.013+.071*sec);
                float w=y*puff(z/32.)*puff((p.x+336.-6.86*sec)/311.);
                float east=puff((p.y-985.)/282.)*puff((p.z-276.-.048*p.x+83.*sin(p.x*.009+.11*sec))/114.)*smoothstep(136.,651.,p.x);
                float cloud=puff((p.y-656.)/548.)*puff((p.z-631.+47.*sin(p.x*.009-.092*t))/458.);
                if(w+east+cloud>.004){
                    vec3 a=(p-vec3(8.763*t,.74*t,.65*t))*vec3(.009,.008,.012);
                    float detail=fbm(a);
                    cirrus=cloud*(.17+.63*smoothstep(.351,.774,detail))*.000424;
                    stratus=east*smoothstep(.325,.718,detail)*.00178;
                    if(w>.002)stratus+=w*smoothstep(.258,.682,fbm(a*vec3(2.2,2.4,4.71)))*.00672;
                }
            }
            // Winds tear two low banks into ribbons between the viewer and the wing fringe.
            if(p.z>125.&&p.z<747.&&p.y>0.&&p.y<840.){
                float crosswind=p.x-10.54*t;
                float bank=puff((p.y-401.)/145.);
                float profile=p.z-378.+.104*crosswind+29.*sin(.0072*crosswind+.0097*p.y+.384);
                float west=puff((crosswind+719.)/401.)*puff(profile/62.);
                float white=puff((crosswind-683.)/368.)*puff((profile-61.+.198*crosswind)/79.);
                float c=(west+.85*white)*bank;
                if(c>.002){
                    float ripple=fbm(vec3(crosswind,p.y+.79*t,p.z+.312*t)*vec3(.0147,.012,.039));
                    float attenuation=1.-.49*smoothstep(13.1,18.34,sec);
                    stratus+=.00811*attenuation*c*smoothstep(.305,.686,ripple);
                }
            }
            // Sea fog blowing off the dense building line, split in two where the towers rise through it.
            if(p.y>18.&&p.y<893.&&p.z>85.&&p.z<521.){
                vec3 q=p-vec3(10.74*t,1.18*t,.31*t);
                float mist=puff((p.y-322.-.036*p.x)/107.);
                float ht=p.z-246.+.257*p.x+23.*sin(q.x*.0113+.736)+8.4*cos(q.y*.009);
                float c=puff((q.x+368.)/311.)*mist*puff(ht/27.5);
                float ribbon=puff((p.y-623.)/127.)*puff((p.z-216.+.117*p.x-41.*cos(.0074*q.x))/47.)*puff((q.x+298.)/289.);
                if(c+ribbon>.003){
                    float lift=1.-.69*smoothstep(11.,16.,sec);
                    float ink=fbm(q*vec3(.013,.011,.039));
                    stratus+=lift*(.00691*c+.0037*ribbon)*smoothstep(.289,.74,ink);
                }
            }
            // High shreds break the clean silhouette on the rise, then continue past the empty roofs.
            if(p.z>635.&&p.y>-815.&&p.y<1107.){
                float u=p.x-14.21*t;
                float z=p.z-944.+.22*u+42.*cos(.0054*u-.0052*p.y);
                float layer=puff((p.y-317.)/296.)*puff(z/101.)*(.63+.2*sin(.005*u));
                if(layer>.003){
                    float k=fbm(vec3(u,p.y-2.04*t,p.z)*vec3(.0089,.0097,.026));
                    cirrus+=layer*smoothstep(.35,.74,k)*.00236;
                }
            }
            if(p.y>211.&&p.y<1357.&&p.x<938.&&p.x>-888.&&p.z<1400.){
                vec2 wakes=trail(p,sec,-1.)+trail(p,sec,1.);
                dust=wakes.x*.00411+wakes.y*.00394;
            }
            // The front of the deck of cloud hugs the upper floors, and breaks across the wing root.
            // Airflow over the river comes from the west. The wake catches the ribbon from below.
            if(p.z>157.&&p.z<668.&&p.y>-182.&&p.y<858.){
                float x=p.x-10.54*t;
                float u=p.y-308.-.14*x;
                float lift=smoothstep(12.88,16.98,sec);
                float z=p.z-318.-.049*x+27.*sin(x*.0078+.0039*p.y-.134*t)
                          -67.*lift*puff(x/259.);
                float d=puff(u/107.)*puff(z/38.)*puff((x-27.)/557.);
                float high=puff((u-43.)/164.)*puff((z-121.+.302*x)/91.)*puff((x-241.)/461.);
                if(d+high>.004){
                    float k=fbm(vec3(x,p.y-t*2.4,p.z-lift*49.)*vec3(.0134,.0118,.0386));
                    float g=smoothstep(.294,.733,k);
                    stratus+=.00271*d*g*(1.-.62*lift);
                    cirrus+=.00089*high*g;
                }
            }
            float total=fog+glow+stratus+cirrus+dust;
            if(total>1.e-8){
                float a=exp(-stepv*total);
                vec3 low=mix(vec3(.027,.047,.079),vec3(.053,.088,.125),phase);
                vec3 c=fog*low+glow*vec3(.046,.065,.079)+stratus*vec3(.093,.139,.177)
                    +cirrus*vec3(.049,.083,.128)+dust*vec3(.19,.222,.249);
                sum+=trans*(1.-a)*c/total;trans*=a;
            }
        }
        if(hit>2371.){
            float f=smoothstep(2371.,3735.,hit)*(.144+.32*puff((ray.z-.21)/.227));
            vec3 h=mix(vec3(.042,.081,.131),vec3(.016,.033,.052),alt);
            sum+=trans*f*h;trans*=1.-f;
        }
    }
    // Skylight through high wet clouds. Forward scatter peaks around the actual moon direction.
    vec3 moon=normalize(vec3(367.,1134.,744.));
    float phi=max(.0,1.-dot(ray,moon));
    float lobe=.62*exp(-14.*phi)+.38*exp(-3.83*phi);
    float fade=smoothstep(.066,.496,ray.z);
    float distanceGate=smoothstep(1420.,3421.,hit);
    float gap=.61+.52*fbm((origin+ray*2440.-vec3(9.*sec,2.*sec,.6*sec))*.0045);
    float sheen=fade*lobe*gap*(.050*distanceGate+.008*(1.-trans));
    sum+=trans*sheen*vec3(.65,1.,1.21);
    // The moving volume itself receives far less direct skylight below the deck.
    // Folded white surfaces retain their lit upper lobes and the rim facing the sky.
    vec3 pos=origin+ray*hit;
    float shell=(1.-smoothstep(2560.,3294.,hit))*smoothstep(217.,462.,pos.z);
    float aloft=smoothstep(636.,1269.,pos.z);
    float backlight=smoothstep(.175,.625,ray.z)*.23+.77;
    vec3 reflected=max(vec3(.0),texture(bufferLight,uv).rgb);
    float irradiance=dot(reflected,vec3(.224,.691,.085));
    // Moonlit membranes have a different response than the dense warm hairs in shadow.
    float cold=smoothstep(-.034,.246,(reflected.b-reflected.r)/(.014+irradiance));
    float layer=smoothstep(.029,.192,irradiance);
    float roof=smoothstep(156.,278.,pos.z)*(1.-smoothstep(2510.,3235.,hit));
    float shade=roof*(.388+.16*aloft)*backlight;
    float facing=mix(.686,1.082,smoothstep(-.511,.472,ray.x));
    float white=shell*cold*(.337+.445*layer)*facing;
    sum+=trans*white*reflected*vec3(1.129,1.006,.825);
    sum+=trans*roof*(1.-cold)*smoothstep(.082,.27,irradiance)*vec3(.0119,.0074,.0041);
    // Retain the original broken reflection in the wave geometry, with a smaller gain
    // on the moonlit specular range than in the direct view through the air.
    float seaHit=(1.-smoothstep(-119.5,-118.4,pos.z))*smoothstep(-122.,-120.6,pos.z);
    float glint=smoothstep(.011,.049,irradiance)*(1.-smoothstep(.071,.238,irradiance));
    sum+=trans*reflected*seaHit*cold*glint*vec3(.282,.246,.203);
    trans*=1.-shade;
    lightfield=vec4(sum,trans);
}
