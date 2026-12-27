% Add the original VKGong strike and time integration directories to the path first.
function capture(destination)
  rows = [];
  for rate = [24000,48000]
    frames = round(.041*rate);
    ix = round((.005:.0005:.040)*rate)+1;
    for duration = [.001,.003]
      for field = [0,1]
        for impulse = [.5,1,1.5]
          if impulse < 1.5 && (field==0 || duration>.001 || rate==24000)
            continue;
          end
          hit = StrikeExcitation(0,2*impulse/duration,duration/2,rate,frames);
          assert(abs(sum(hit)/rate-impulse)<1e-10);
          H = reshape(field*1e5*[1,.35;.35,.75],1,2,2);
          C = ones(2,1)*rate^2;
          C1 = (2*pi*[100;300]/rate).^2 - 2;
          q = ftime_imperfect_verlet(2,1,zeros(2,1),H,C,C1,ones(2,1),frames,2,[hit';zeros(1,frames)]/rate^2,eye(2));
          v = (q(ix+1,:)-q(ix-1,:))*rate/2;
          rows = [rows; repmat([rate,duration,field,impulse],numel(ix),1),q(ix,:),v];
        end
      end
    end
  end
  save('-ascii','-double',destination,'rows');
end
