
airline_dict = { "LH" : "Lufthansa", "B6" : "JetBlue Airways", "AF" : "Air France", "TK" : "Turkish Airlines", "DL" : "Delta Air Lines", "JL" : "Japan Airlines", "KL" : "KLM", "OS" : "Austrian Airlines", "AA" : "American Airlines", "UA" : "United Airlines", "LX" : "Swiss International Air Lines", "IB" : "Iberia Airlines", "BA" : "British Airways", "QA" : "Qatar Airways", "EK" : "Emirates Airlines", "HA" : "Hawaiian Airlines", "QR": "Qatar Airways"}
origin_dict = { "IAD" : "Washington DC - Dulles International", "ORD" : "Chicago (IL), O'Hare International Airport", "ATL" : "Atlanta (GA) - Hartsfield Atlanta International Airport", "ONT" : "Ontario (CA)", "LAX" : "Los Angeles (CA) - International", "DCA" : "Washington DC - Ronald Reagan National", "SFO" : "San Francisco - International Airport, SA", "BOS" : "Boston (MA) - General Edward Lawrence Logan", "IAH" : "Houston, TX - George Bush Intercontinental Airport", "LAS" : "Las Vegas (NV)", "EWR" : "New York - Newark (NJ)", "JFK" : "New York - John F. Kennedy (NY)", "HNL" : "Honolulu (HI) - Honolulu International Airport", "MIA" : "Miami (FL)", "ASE" : "Aspen, (CO) - Aspen-Pitkin County Airport", "SAN" : "San Diego - Lindberg Field International (CA)", "LGA" : "New York - LaGuardia (NY)", "LGW": "London - Gatwick", "LHR": "London - Heathrow", "DXB": "Dubai - Dubai International Airport", "YYZ": "Toronto - Toronto Pearson International Airport", "STN": "London - Stansted", "HOU": "Houston - William P.Hobby International Airport", "LCY": "London - City Airport" }
destination_dict = { "IAD" : "Washington DC - Dulles International", "ORD" : "Chicago (IL), O'Hare International Airport", "ATL" : "Atlanta (GA) - Hartsfield Atlanta International Airport", "ONT" : "Ontario (CA)", "LAX" : "Los Angeles (CA) - International", "DCA" : "Washington DC - Ronald Reagan National", "SFO" : "San Francisco - International Airport, SA", "BOS" : "Boston (MA) - General Edward Lawrence Logan", "IAH" : "Houston, TX - George Bush Intercontinental Airport", "LAS" : "Las Vegas (NV)", "EWR" : "New York - Newark (NJ)", "JFK" : "New York - John F. Kennedy (NY)", "HNL" : "Honolulu (HI) - Honolulu International Airport", "MIA" : "Miami (FL)", "ASE" : "Aspen, (CO) - Aspen-Pitkin County Airport", "SAN" : "San Diego - Lindberg Field International (CA)", "LGA" : "New York - LaGuardia (NY)", "LHR" : "London - Heathrow", "LOS" : "Lagos - Murtala Muhammed Airport", "DEL" : "Delhi - Indira Gandhi International Airport", "AUA" : "Aruba - Reina Beatrix International, Oranjestad", "LGW" : "London - Gatwick", "BOM" : "Bombay (Mumbai) - Chhatrapati Shivaji International", "PVG" : "Shanghai - Pu Dong", "MLE" : "Male - Velana International Airport", "CDG" : "Paris - Charles de Gaulle", "STN" : "London - Stansted", "DXB" : "Dubai - Dubai International Airport", "BKK" : "Bangkok, Suvarnabhumi International", "BCN" : "Barcelona", "SIN" : "Singapore - Changi", "DPS" : "Denpasar/Bali", "CUN" : "Cancun", "ACC" : "Accra - Kotoka International Airport", "CPT" : "Cape Town - Cape Town International Airport", "NRT" : "Tokyo - Narita", "HND" : "Tokyo - Haneda", "PEK" : "Beijing", "PKX" : "Beijing Daxing International Airport", "SJD" : "Los Cabos", "GIG" : "Rio de Janeiro - Galeao", "SYD" : "Sydney - Sydney Airport", "SDU" : "Rio de Janeiro - Santos Dumont", "ORY" : "Paris - Orly", "YYZ" : "Toronto - Toronto Pearson International Airport", "LCY" : "London - City Airport" }
score_dict = {
        "low": "Prices are great now.",
        "high": "Prices are high now and wait to book",
        "risky": "Prices are volatile now"
}


def generate_template(body):
        return f"""<div style="margin:0;padding:0;background-color:#efefef;color:#000000">
    
    
    <table style="border-collapse:collapse;table-layout:fixed;border-spacing:0;vertical-align:top;min-width:320px;margin:0 auto;background-color:#bdb79d;width:100%" cellpadding="0" cellspacing="0">
      <tbody>
        <tr style="vertical-align:top">
          <td style="word-break:break-word;border-collapse:collapse!important;vertical-align:top">
            
            <div class="m_-4844956777587176319u-row-container" style="padding:15px 0px 0px;background-color:#efefef">
              <div class="m_-4844956777587176319u-row" style="margin:0 auto;min-width:320px;max-width:500px;word-wrap:break-word;word-break:break-word;background-color:transparent">
                <div style="border-collapse:collapse;display:table;width:100%;background-color:transparent">
                  
                  
                  <div class="m_-4844956777587176319u-col m_-4844956777587176319u-col-100" style="max-width:320px;min-width:500px;display:table-cell;vertical-align:top">
                    <div style="width:100%!important">
                      
                      <div style="padding:0px;border-top:0px solid transparent;border-left:0px solid transparent;border-right:0px solid transparent;border-bottom:0px solid transparent">
                        
                        <table style="font-family:Mulish,sans-serif" role="presentation" cellpadding="0" cellspacing="0" width="100%" border="0">
                          <tbody>
                            <tr>
                              <td style="word-break:break-word;padding:0px;font-family:Mulish,sans-serif" align="left">
                                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                                  <tbody><tr>
                                    <td style="padding-right:0px;padding-left:0px" align="center">
                                      <img align="center" border="0" src="https://ci6.googleusercontent.com/proxy/GLaiPe-kYqOCDdTsDJ00rQ4jd31YuXVxDqjgM1ZHnSxaaco44lywiGZ-qiCiSj685ud4prUsWkG2XzVt2aCtLT4GdxI5uhl80QbBmbtV644LK6hg=s0-d-e1-ft#https://seatcash.premiumx.ai/assets/images/email/email-banner.png" alt="premiumx" title="premiumx" style="outline:none;text-decoration:none;clear:both;display:inline-block!important;border:none;height:auto;float:none;width:100%;max-width:500px" width="500" class="CToWUd a6T" data-bit="iit" tabindex="0"><div class="a6S" dir="ltr" style="opacity: 0.01; left: 700px; top: 272px;"><div id=":oc" class="T-I J-J5-Ji aQv T-I-ax7 L3 a5q" role="button" tabindex="0" aria-label="Download attachment " jslog="91252; u014N:cOuCgd,Kr2w4b,xr6bB" data-tooltip-class="a1V" data-tooltip="Download"><div class="akn"><div class="aSK J-J5-Ji aYr"></div></div></div></div>
                                    </td>
                                  </tr>
                                </tbody></table>
                              </td>
                            </tr>
                          </tbody>
                        </table>
                        
                      </div>
                      
                    </div>
                  </div>
                  
                  
                </div>
              </div>
            </div>
            <div class="m_-4844956777587176319u-row-container" style="padding:0px;padding-bottom:15px;background-color:#efefef">
              <div class="m_-4844956777587176319u-row" style="margin:0 auto;min-width:320px;max-width:500px;word-wrap:break-word;word-break:break-word;background-color:#fff;background-image:url(https://ci3.googleusercontent.com/proxy/BARCEQli3qbPAeiWFj0hjv8I-jqf0Al3_SQ2pQQdsspRMWeSBwkX9aFZiBIld7qfp0f3h9XLKBAJcjsenZ0pJRwEVHxT9VdRaqrWvy_spiGjf5bXRkIhbh2baYl8jA=s0-d-e1-ft#https://seatcash.premiumx.ai/assets/images/email/tokyo-skyline-combined.png),url(https://ci3.googleusercontent.com/proxy/vbr9SuNI5LZSLOJiwdbelU7kxau-oF_HgQzbuCfGYOAgFLpkg9PNsANVcYa928cAGlZr_Jsb5fY3wkSL9Wm_zJQKUCavKPsBZTF4esAjAvo=s0-d-e1-ft#https://seatcash.premiumx.ai/assets/images/email/seatcash.png),url(https://ci4.googleusercontent.com/proxy/hPfLa7C6HwFJ67Zcafs7Mk1k4momfTqStDiv4zXANdQNbeF4YLURYYYRk1JDARj2bjsE2V_dFwXWP_gNuysMk5BtjekEkSvpE_2Rb4k1Okh5ignq=s0-d-e1-ft#https://seatcash.premiumx.ai/assets/images/email/bg-email-top.png);background-size:contain,14%,40%;background-position:bottom,right top,left top;background-repeat:repeat-x,no-repeat,no-repeat">
                <div style="border-collapse:collapse;display:table;width:100%;background-color:transparent">
                  
                  
                  <div class="m_-4844956777587176319u-col m_-4844956777587176319u-col-100" style="max-width:320px;min-width:500px;display:table-cell;vertical-align:top">
                    <div style="width:100%!important">
                      
                      <div style="padding:0px;border-top:0px solid transparent;border-left:0px solid transparent;border-right:0px solid transparent;border-bottom:0px solid transparent">
                        

                        <table style="font-family:Mulish,sans-serif" role="presentation" cellpadding="0" cellspacing="0" width="100%" border="0">
                          <tbody>
                            <tr>
                              <td style="word-break:break-word;padding:100px 35px 100px;font-family:Mulish,sans-serif;overflow:hidden" align="left">
                                
                                <div style="color:#0b0b0b;line-height:150%;text-align:left;word-wrap:break-word;overflow:hidden">
                                  <p style="font-size:14px;line-height:150%;margin-bottom:15px">
                                    <span style="font-size:18px;line-height:24px;font-weight:900;color:#3b384d">There’s been a price change on the following destinations and dates:</span>
                                  </p>
                                  {body}
                                </div>
                              </td>
                            </tr>
                          </tbody>
                        </table>
                        
                      </div>
                      
                    </div>
                  </div>
                  
                  
                </div>
              </div>
            </div>
            
          </td>
        </tr>
      </tbody>
    </table>
</div>"""


def generate_airline_table(airline, item):
        addon = ""
        if item["priceChanged"]:
          addon += f"""
          <div>
					<div style="white-space:nowrap;line-height:16px;padding-bottom:4px">
          <span style="color:#222;font-size:14px;text-decoration:line-through">${item['updatedPrice']:.2f}</span>
          <span style="font-size:16px;font-weight:700;margin-left:2px;white-space:nowrap;color:#d0021b">${item['oldPrice']:.2f}</span>
          </div>
	
				</div>
          """
        if item["scoreChanged"]:
          addon += f"""
          <div>
					<div style="white-space:nowrap;line-height:16px;padding-bottom:4px">
          <span style="color:#222;font-size:14px;text-decoration:line-through">{item['updatedScore']}</span>
          <span style="font-size:16px;font-weight:700;margin-left:2px;white-space:nowrap;color:#d0021b">{item['oldScore']}</span>
          </div>
	
				</div>
          """

        return f"""
		 <table bgcolor="#ffffff" border="0" cellpadding="0" cellspacing="0" role="presentation" style="border-bottom-left-radius:3px;border-bottom-right-radius:0;border-color:#f0f0f0 #f0f0f0 #e0e0e0;border-style:solid;border-width:1px;background-color:#fff;padding:0;border-spacing:0;max-width:600px;min-width:332px;margin:0;width:100%;border-bottom:0;border-top:0;">
		    <tbody>
		       <tr>
			  <td colspan="4" style="border-top:#e7e5e5 solid 1px;line-height:0">&nbsp;</td>
		       </tr>
		       <tr>
			  <td style="min-width:20px;width:20px"></td>
			  <td valign="middle" style="text-align:left;padding:18px 5px 18px 0;width:32px"><a href="https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk" target="_blank" data-saferedirecturl="https://www.google.com/url?q=https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk&amp;source=gmail&amp;ust=1676635761703000&amp;usg=AOvVaw3xX5bEdoKdjBJYu-4WY2S2"><img alt="Multiple airlines" src="https://ci4.googleusercontent.com/proxy/9rcYoyJ8CjcFEg0Gk40AcmvfzeZjKREmFtSPRvGHlSPSFyHMs23PZFI9z_SZMSeOoRvpLdbfeZnxk0warBTA5Mq7bWB-Icv2aSUgXToc6g=s0-d-e1-ft#https://www.gstatic.com/flights/airline_logos/70px/multi.png" style="height:35px;max-height:35px" class="CToWUd" data-bit="iit"></a></td>
			  <td style="font-family:Roboto,Arial,sans-serif;padding:18px 5px 18px 20px;line-height:24px">
			     <a href="https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk" style="text-decoration:none" target="_blank" data-saferedirecturl="https://www.google.com/url?q=https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk&amp;source=gmail&amp;ust=1676635761704000&amp;usg=AOvVaw3d3C13KK8Jgs87teDzSsS3">
				<div style="font-size:16px;color:#222;white-space:nowrap">{airline}</div>
				<div style="font-size:11px;color:#7f7f7f"></div>
			     </a>
			  </td>
			  <td style="font-family:Roboto,Arial,sans-serif;font-size:14px;padding:26px 25px 18px 10px;text-align:right;vertical-align:top;line-height:24px">
			     <a href="https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk" style="text-decoration:none" target="_blank" data-saferedirecturl="https://www.google.com/url?q=https://notifications.google.com/g/p/AKWoLQiR10IbHDrcub6_dFD3wm0ZHZHzIgr9viQIg4SW9smLi2198DdsnMmOR4oKKsRUAk9mNyrGOM6Yvous-PlKECI-0FDLk6oAHbbM3UAOMKZpfwuySvrNqN2MIV2_l6Iale171JQFXP_00Ft1tjcTAPC3Hu9k-dxwH7EWUW_Gyjlh-y8W5Y1MQ2uPolXjUUhZQmGnqVajC4xwWb4dBjFrQmfkZu4A2-rmldLZx_r4kL-RLyKxCM3XuJVUMwlTXZE7n58EyUSOXODnP9lCbZey0P8iYBgbjIWC7smV3u5tDxtoYPQdzWJjxNUuvAD4pYoaRlqfrYvj-4UsvSRPoRikfFLpOzxhFArX1SU4RL_ZLgip8KbC-7RI--oWBA_ZUMw4dQvyj1i9AgUEUzTc3AbuA5I8MBXm4Cw5ul4t2BMmvzvOT44dODdVwKqB2dz2bL5PNAZ6TrYL4bOdwWerLl8tJ6hvvQ-8pe2DpCtdDXaBjvCHEc5-faLQuttBmdriBthsjjUHwXEROfkm2p8ZDbCI09BShiPQ2JHhqGOkw1wpM04VVO4Rf-OYTe-BZBlrtRyBjvJhszkMEW_cOCTU6z3YhHTADD95NzIiUHDM0tVRfqScbfVAq0NsJxxdecU7KV2Zahyz3a1WBCuNYB5DTaIijgMImLJqpskCs1B-7tlhSl-g3gTpvSm2du6iMXfPQWA5bcVq7TV2t4aM7Tkf7TqmSgqWFhAD6MPvnor9FTsy89b5rFXcLjABXyoq-G9iBg76soL7wQ7eoGIE_UmsbPNBxThjXM6654o0Zfcy56gWZiCyL5PboTqJ7MuIktIvO7WR3DxJfPk&amp;source=gmail&amp;ust=1676635761704000&amp;usg=AOvVaw3d3C13KK8Jgs87teDzSsS3">
              {addon}
			     </a>
			  </td>
		       </tr>
		       <tr>
			  <td colspan="4" style="border-top:1px solid #e7e5e5;line-height:0">&nbsp;</td>
		       </tr>
		       
		       
		       
		    </tbody>
		 </table>
        """


def generate_search_table(travel_location, travel_dates, trip_type, item):
        temp = ""
        if item["aggregate"] == "market":
          addon = ""
          if item["priceChanged"]:
            addon += f"""
            <div>
            <div style="white-space:nowrap;line-height:16px;padding-bottom:4px">
            <span style="color:#222;font-size:14px;text-decoration:line-through">${item['updatedPrice']:.2f}</span>
            <span style="font-size:16px;font-weight:700;margin-left:2px;white-space:nowrap;color:#d0021b">${item['oldPrice']:.2f}</span>
            </div>
    
          </div>
            """
          if item["scoreChanged"]:
            addon += f"""
            <div>
            <div style="white-space:nowrap;line-height:16px;padding-bottom:4px">
            <span style="color:#222;font-size:14px;text-decoration:line-through">{item['updatedScore']}</span>
            <span style="font-size:16px;font-weight:700;margin-left:2px;white-space:nowrap;color:#d0021b">{item['oldScore']}</span>
            </div>
    
          </div>
            """ 

          temp = f"""
                <td style="font-family:Roboto,Arial,sans-serif;font-size:14px;padding:18px 25px 18px 10px;text-align:right;vertical-align:top;width:100px;line-height:24px">
		<a href="https://notifications.google.com/g/p/AKWoLQghUs-x5KoVL8DWHWo8CyvQVcFZJ67xrFYldePXLceqm26mFEgwyAu_XNh0L05PTryeuujsHk7mXtKc5UaEcOIyYI8CUynFgL_ZBrspqBUVeH7GnnCu8reCWiYGkzWgm--XNicwmk7mdbgejZrKvY9-mlD8i3BVyQ8Ed8qA5Tn6VJvBOJ3l_FmxLpbfefG69uQWGhIymOR6m9Af8tIQHKzyW-NAmee_NzQYgmKLLFsKEKxZxEDm2ONcrz0nBvj5hM8_0zO4TrUGXJJjPU8AepI5Z4xc30HoeIkwRhEJGRUi0OBAfbLFDcZbFiZbNLcfpzauJa1QToaUnGiz5N5MYnGgJ3UmDdcPQz3c3m6omLK7DI7QUDwHglcv_deJBnoPrnzu9wUrHCDazwTk5tARyb9LZs0pbiyMusXycD3ZPF9CTQEAZg" style="text-decoration:none" target="_blank" data-saferedirecturl="https://www.google.com/url?q=https://notifications.google.com/g/p/AKWoLQghUs-x5KoVL8DWHWo8CyvQVcFZJ67xrFYldePXLceqm26mFEgwyAu_XNh0L05PTryeuujsHk7mXtKc5UaEcOIyYI8CUynFgL_ZBrspqBUVeH7GnnCu8reCWiYGkzWgm--XNicwmk7mdbgejZrKvY9-mlD8i3BVyQ8Ed8qA5Tn6VJvBOJ3l_FmxLpbfefG69uQWGhIymOR6m9Af8tIQHKzyW-NAmee_NzQYgmKLLFsKEKxZxEDm2ONcrz0nBvj5hM8_0zO4TrUGXJJjPU8AepI5Z4xc30HoeIkwRhEJGRUi0OBAfbLFDcZbFiZbNLcfpzauJa1QToaUnGiz5N5MYnGgJ3UmDdcPQz3c3m6omLK7DI7QUDwHglcv_deJBnoPrnzu9wUrHCDazwTk5tARyb9LZs0pbiyMusXycD3ZPF9CTQEAZg&amp;source=gmail&amp;ust=1676635761703000&amp;usg=AOvVaw1w9XFlY5zQ56e6C43pvrWl">
		    {addon}
		 </a>  
	      </td>
                """

        return f"""<table bgcolor="#ffffff" border="0" cellpadding="0" cellspacing="0" role="presentation" style="border-bottom-left-radius:3px;border-bottom-right-radius:0;border-color:#f0f0f0 #f0f0f0 #e0e0e0;border-style:solid;border-width:1px;background-color:#fff;padding:0;border-spacing:0;max-width:600px;min-width:332px;margin:0;width:100%">
	<tbody>
	   
	   <tr>
	      <td colspan="3" style="color:#000;font-family:Roboto,Arial,sans-serif;font-size:16px;font-weight:400;line-height:24px;margin:4px 0 14px;padding:13px 22px 13px 17px">
		 <a href="https://notifications.google.com/g/p/AKWoLQghUs-x5KoVL8DWHWo8CyvQVcFZJ67xrFYldePXLceqm26mFEgwyAu_XNh0L05PTryeuujsHk7mXtKc5UaEcOIyYI8CUynFgL_ZBrspqBUVeH7GnnCu8reCWiYGkzWgm--XNicwmk7mdbgejZrKvY9-mlD8i3BVyQ8Ed8qA5Tn6VJvBOJ3l_FmxLpbfefG69uQWGhIymOR6m9Af8tIQHKzyW-NAmee_NzQYgmKLLFsKEKxZxEDm2ONcrz0nBvj5hM8_0zO4TrUGXJJjPU8AepI5Z4xc30HoeIkwRhEJGRUi0OBAfbLFDcZbFiZbNLcfpzauJa1QToaUnGiz5N5MYnGgJ3UmDdcPQz3c3m6omLK7DI7QUDwHglcv_deJBnoPrnzu9wUrHCDazwTk5tARyb9LZs0pbiyMusXycD3ZPF9CTQEAZg" style="text-decoration:none" target="_blank" data-saferedirecturl="https://www.google.com/url?q=https://notifications.google.com/g/p/AKWoLQghUs-x5KoVL8DWHWo8CyvQVcFZJ67xrFYldePXLceqm26mFEgwyAu_XNh0L05PTryeuujsHk7mXtKc5UaEcOIyYI8CUynFgL_ZBrspqBUVeH7GnnCu8reCWiYGkzWgm--XNicwmk7mdbgejZrKvY9-mlD8i3BVyQ8Ed8qA5Tn6VJvBOJ3l_FmxLpbfefG69uQWGhIymOR6m9Af8tIQHKzyW-NAmee_NzQYgmKLLFsKEKxZxEDm2ONcrz0nBvj5hM8_0zO4TrUGXJJjPU8AepI5Z4xc30HoeIkwRhEJGRUi0OBAfbLFDcZbFiZbNLcfpzauJa1QToaUnGiz5N5MYnGgJ3UmDdcPQz3c3m6omLK7DI7QUDwHglcv_deJBnoPrnzu9wUrHCDazwTk5tARyb9LZs0pbiyMusXycD3ZPF9CTQEAZg&amp;source=gmail&amp;ust=1676635761703000&amp;usg=AOvVaw1w9XFlY5zQ56e6C43pvrWl">
		    <div style="font-size:16px;color:#222;font-weight:700"> {travel_location} </div>
		    <div style="font-size:14px;color:#222;white-space:nowrap">{travel_dates}</div>
		    <div style="font-size:14px;color:#7f7f7f"><span>{trip_type}</span></div>
		 </a>
	      </td>
	      {temp}
	   </tr>


	</tbody>
     </table>
        """